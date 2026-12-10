"""Process-backed agent channels and serial, budget-free selection."""
from __future__ import annotations
import json, os, re, stat, subprocess, sys, tempfile, time
from collections.abc import Callable, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from inspect import signature
from pathlib import Path
from typing import Protocol; from uuid import uuid4
from . import process_tree as _process_tree
from .canonical import canonical_bytes, content_hash
from .channel_probe import Group, ProbeResult, PROBE_TIMEOUT_S, probe_serial, probe_with_retries, record_probe
from .process_tree import (ProcessResult, _LINUX_OWNER, _ProcessNotStarted, _before_spawn,
                           _direct_executable, _linux_process, _windows_process, run_process)
from .review_channel import MAX_WALL_S, RETRY_AFTER
_FIELDS = frozenset({"provider", "model", "effort", "project", "prompt_file", "output_file"})
_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")
_BAD_FIELD, TERMINAL_STATE_UNVERIFIABLE = "E_FIELD_OUT_OF_RANGE", "terminal_state_unverifiable"
_NATIVE, _MAX_RECORD_BYTES, _MAX_STDOUT_SCAN_BYTES = ("agy", "codex", "dsh"), 1024 * 1024, 8 * 1024 * 1024
_DSH_BRIDGE = Path(__file__).resolve().parents[2] / "scripts" / "dispatch_session.py"
_IDENTITY = ("channel", "provider", "model", "effort", "project", "timeout_s", "priority", "argv")
_AGY_MAX_CMD_BYTES, _AGY_WIN32 = 65534, os.name == "nt"
_AGY_DENIED = (b"auto-denied", b'required the "command" permission')
_PROBE_PROMPT, _PROBE_LOG = '仅输出下方要求的单个 JSON 回执对象（result 填 {"probe":true}），不要附加其他文字或 Markdown 代码块，不要调用工具、不要写文件。', Path(__file__).resolve().parents[2] / "run" / "channel-probes.jsonl"
TEMP_ENV = ("TEMP", "TMP", "TMPDIR")
_ROUND_PREFIXES = {"probe": "codist-probe-", "dispatch": "codist-dispatch-"}
_ACTIVE_ROUNDS: dict[int, tuple[_RoundEnv, tuple[str, str]]] = {}
LOG_NAMES = ("stdout.log", "stderr.log")
CHANNEL_STARTUP_TRANSIENT = "channel_startup_transient"
def external_temp(root: Path, *, reject_internal: bool = False) -> Path:
    root = root.resolve()
    for candidate in tempfile._candidate_tempdir_list():
        path = Path(candidate).resolve()
        if path.is_relative_to(root):
            if reject_internal:
                raise ValueError(f"{path}; expected a directory outside {root}")
            continue
        try:
            with tempfile.NamedTemporaryFile(dir=path, prefix="codist-preflight-") as probe:
                probe.write(b"codist")
                probe.flush()
        except OSError:
            continue
        return path
    raise ValueError(f"no writable temporary directory outside {root}")
class _RoundEnv(dict[str, str]):
    def __init__(self, directory: str, kind: str):
        super().__init__(os.environ | dict.fromkeys(TEMP_ENV, directory)); self.__kind, self.prefix = kind, _ROUND_PREFIXES[kind]
    kind = property(lambda self: self.__kind)
@contextmanager
def round_temp_env(root: Path, *, prefix: str):
    kind, = (kind for kind, allowed in _ROUND_PREFIXES.items() if allowed == prefix)
    with tempfile.TemporaryDirectory(prefix=(fixed_prefix := _ROUND_PREFIXES[kind]), dir=external_temp(root)) as directory:
        scope = _RoundEnv(directory, kind)
        _ACTIVE_ROUNDS[id(scope)] = (scope, (kind, fixed_prefix))
        try: yield scope
        finally: del _ACTIVE_ROUNDS[id(scope)]
@dataclass(frozen=True, slots=True)
class ExecRequest:
    request_id: str
    prompt: str
    log_dir: Path
    read_only: bool = False
    env: Mapping[str, str] | None = field(default=None, repr=False)
@dataclass(frozen=True, slots=True)
class ExecResult:
    ok: bool
    terminal: str
    error: str = ""
    exit_code: int | None = None
    stdout: Path | None = None
    stderr: Path | None = None
    request_hash: str = ""
    receipt_hash: str = ""
    session_terminal: str | None = None
    last_message: bytes | None = None
    output_bytes: bytes | None = field(default=None, repr=False)
    output_error: str = ""
class Adapter(Protocol):
    def probe(self, group: Group) -> ProbeResult: ...
    def execute(self, group: Group, request: ExecRequest) -> ExecResult: ...
def _identify(group: Group) -> str: return content_hash({key: group[key] for key in _IDENTITY if key in group})
def _custom_template(group: Group) -> tuple[str, ...]:
    argv = group.get("argv")
    if (not isinstance(argv, (list, tuple)) or not argv or not argv[0]
            or any(not isinstance(arg, str) or "\0" in arg for arg in argv)): raise ValueError("expected nonempty argv")
    remainder = _PLACEHOLDER.sub(lambda match: "" if match[1] in _FIELDS else match[0], "\0".join(argv))
    if "{" in remainder or "}" in remainder or {"prompt_file", "output_file"} & set(_PLACEHOLDER.findall(argv[0])): raise ValueError("invalid argv placeholder")
    return tuple(argv)
def _dsh_workspace(root: Path) -> str:
    home = Path(os.environ["DSH_HOME"])
    if not os.environ.get("DSH_WEB_URL") or not (_DSH_BRIDGE.is_file() and (home / ".credentials.yaml").is_file()):
        raise ValueError("DSH host unavailable")
    workspaces = _read_object(home / "storages" / "workspace.json")["tables"]["workspaces"]
    workspace, = (key for key, value in workspaces.items() if isinstance(value, dict)
                  and isinstance(value.get("path"), str) and str(Path(value["path"])) == str(root))
    if not workspace: raise ValueError("empty DSH workspace ID")
    return workspace
def _default_runner(argv: tuple[str, ...], *, cwd: Path, prompt_file: Path, stdout: Path, stderr: Path, timeout: int, env: Mapping[str, str] | None = None) -> ProcessResult:
    return _process_tree._run_tree(argv, cwd=cwd, prompt_file=prompt_file, stdout=stdout, stderr=stderr, timeout=timeout, windows=_windows_process, linux=_linux_process, env=env)
def _agy_stdin_bytes(text: str) -> bytes:
    return (json.dumps({"event": "user", "message": {"role": "user", "content": text}}, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
def _native_argv(group: Group, request: ExecRequest, root: Path, prompt: Path, output: Path,
                 request_hash: str, workspace: str, timeout: int | None) -> tuple[str, ...]:
    channel, provider, model, effort = (group[k] for k in ("channel", "provider", "model", "effort"))
    if channel == "agy":
        schema = {"type": "object", "additionalProperties": False, "required": ["request_hash", "state"],
                  "properties": {"request_hash": {"type": "string", "const": request_hash},
                                 "state": {"enum": ["succeeded", "failed"]}}}
        mode = (("--mode", "plan", "--sandbox") if request.read_only else ("--mode", "accept-edits", "--dangerously-skip-permissions", "--add-dir", str(root)))
        timeout_args = () if timeout is None else ("--print-timeout", f"{timeout}s")
        return ("agy", "--input-format", "stream-json", "--output-format", "stream-json", "--model", model,
                *(() if model.endswith(f"-{effort}") else ("--effort", effort)), *mode, *timeout_args, "--json-schema", canonical_bytes(schema).decode(), "--print=")
    if channel == "codex":
        return ("codex", "--ask-for-approval", "never", "exec", "--json", "--ephemeral",
                "--model", model, "-c", f"model_provider={json.dumps(provider)}",
                "-c", f"model_reasoning_effort={json.dumps(effort)}", "--sandbox",
                "read-only" if request.read_only else "workspace-write", "--cd", str(root),
                "--output-last-message", str(output), "-")
    return (sys.executable, str(_DSH_BRIDGE), "new", "--title", "Codist channel request", "--prompt-file", str(prompt),
            "--workspace", workspace, "--provider", provider, "--model", model, "--effort", effort)
def _records(path: Path, *, root: Path | None = None, raw_non_json: bool = False):
    if (stream := _open_safe(path, root if root is not None else path.parent)) is None: raise OSError("unsafe or unreadable stream")
    rem = _MAX_STDOUT_SCAN_BYTES
    with stream:
        while rem > 0 and (raw := stream.readline(min(_MAX_RECORD_BYTES, rem) + 1)):
            if len(raw) > _MAX_RECORD_BYTES or len(raw) > rem:
                yield None; return
            rem -= len(raw); line = ""
            try:
                line = raw.decode("utf-8-sig") if raw_non_json else raw
                record = json.loads(line)
            except (ValueError, RecursionError) as exc:
                if raw_non_json and ((nul := b"\0" in raw) or (bad := any(t in raw for t in _AGY_DENIED)) or not isinstance(exc, json.JSONDecodeError) or line.lstrip().startswith("{")):
                    yield None if nul else (raw if bad else None)
                continue
            if isinstance(record, dict): yield record
            elif raw_non_json: yield raw
        if rem == 0 and stream.read(1): yield None
def _read_object(path: Path) -> dict:
    body = read_bounded_file(path, root=path.parent, limit=_MAX_RECORD_BYTES)
    if body is None or len(body) > _MAX_RECORD_BYTES or not isinstance(value := json.loads(body), dict): raise ValueError("expected a bounded JSON object")
    return value
def _has_denied(path: Path) -> bool:
    if (stream := _open_safe(path, path.parent)) is None: raise OSError("unsafe or unreadable stderr")
    tail, rem = b"", _MAX_STDOUT_SCAN_BYTES
    with stream:
        while rem > 0 and (chunk := stream.read(min(65536, rem))):
            rem -= len(chunk); buf = tail + chunk
            if any(token in buf for token in _AGY_DENIED): return True
            tail = buf[-64:]
        if rem == 0 and stream.read(1): raise OSError("stderr exceeded scan limit")
    return False
def _agy_failed(terminal: dict, body: dict, is_event: bool) -> bool:
    return (any(obj.get("is_error") is True or obj.get("denied_actions") or obj.get("error") for obj in (body, terminal))
            or (body.get("status") != "SUCCESS" if is_event else body.get("status") not in (None, "SUCCESS")))
def _native_terminal(channel: str, stdout: Path, stderr: Path, output: Path, request_hash: str) -> tuple[str | None, str, bytes | None]:
    if channel == "agy":
        if _has_denied(stderr): return "failed", "", None
        terminal, denied, truncated, assistant_text = None, False, False, ""
        for item in _records(stdout, raw_non_json=True):
            if item is None: truncated = True
            elif isinstance(item, bytes): denied = denied or any(token in item for token in _AGY_DENIED)
            elif item.get("type") == "result" or item.get("event") == "result":
                if terminal is not None: return None, "", None
                terminal = item
            elif terminal is None and item.get("type") == "assistant":
                assistant_text = _content_text(msg.get("content") if isinstance(msg := item.get("message"), dict) else item.get("content"))
        if denied: return "failed", "", None
        is_event = terminal is not None and terminal.get("event") == "result"
        body = None if truncated or terminal is None else (terminal.get("result") if is_event else terminal)
        if not isinstance(body, dict): return None, "", None
        if _agy_failed(terminal, body, is_event): return "failed", "", None
        receipt = body.get("structured_output")
        if (isinstance(receipt, dict) and set(receipt) == {"request_hash", "state"}
                and receipt["request_hash"] == request_hash and receipt["state"] in ("succeeded", "failed")):
            keys = ("response", "text", "message") if is_event else ("response", "result", "text")
            txt = next((t for k in keys if (t := _content_text(body.get(k))).strip()), "") if any(k in body for k in keys) else assistant_text
            return receipt["state"], content_hash(receipt), (b"invalid_unicode_surrogate_in_agy" if (msg_bytes := (b"" if not txt.strip() else _utf8_bytes(txt))) is None else msg_bytes)
        return None, "", None
    terminal, last_msg, extra, truncated = None, "", False, False
    for record in _records(stdout):
        if record is None: truncated = True; break
        if record.get("type") in ("turn.completed", "turn.failed"):
            if terminal is not None: extra = True; break
            terminal = record
        elif terminal is None and (msg := _codex_msg(record)) is not None:
            last_msg = msg
    if truncated or terminal is None or extra: return None, "", None
    state = "failed" if terminal["type"] == "turn.failed" else "succeeded"
    raw_output = read_bounded_file(output, root=output.parent, limit=_MAX_RECORD_BYTES)
    receipt_src = raw_output if raw_output else (_utf8_bytes(last_msg) if raw_output == b"" or (raw_output is None and not os.path.lexists(output)) else None)
    if receipt_src and len(receipt_src) <= _MAX_RECORD_BYTES:
        with suppress(ValueError, RecursionError):
            receipt = json.loads(receipt_src)
            if (isinstance(receipt, dict) and set(receipt) == {"request_hash", "result"}
                    and receipt["request_hash"] == request_hash
                    and (encoded := _receipt_bytes(receipt["result"])) is not None):
                return state, content_hash(receipt), encoded
    return state, "", None
def _execution_context(group: Group, legacy_timeout_s: int | None, *, supervised: bool = False) -> tuple[Path, int | None]:
    root = Path(group["project"]).resolve(strict=True)
    timeout = (None if supervised else legacy_timeout_s) if group["timeout_s"] is None else group["timeout_s"]
    bad_timeout = (timeout is not None and (type(timeout) is not int or timeout <= 0)) if supervised else (type(timeout) is not int or timeout <= 0)
    if (not root.is_dir() or bad_timeout or any(not isinstance(group[key], str) or "\0" in group[key] for key in ("provider", "model", "effort"))): raise ValueError("invalid project, timeout or identity")
    return root, timeout
def _runner_accepts_env(runner: Callable[..., ProcessResult]) -> bool:
    try: signature(runner).bind_partial(None, env=None)
    except (TypeError, ValueError): return False
    return True
class ChannelAdapter:
    def __init__(self, *, runner: Callable[..., ProcessResult] | None = None,
                 fake_available: Callable[[Group], bool] = lambda group: True,
                 legacy_timeout_s: int | None = MAX_WALL_S,
                 control: _process_tree.TreeControl | None = None, live_probe: bool = False):
        if control is not None and not isinstance(control, _process_tree.TreeControl): raise TypeError("control must be a TreeControl")
        bound = getattr(runner, "__self__", None) if getattr(runner, "__func__", None) is _process_tree.TreeControl.runner else None
        self._control = control if control is not None else (bound if isinstance(bound, _process_tree.TreeControl) else None)
        self._runner = (self._control.runner if self._control is not None else _default_runner) if runner is None else runner
        self._fake_available, self._legacy_timeout_s, self._live_probe = fake_available, legacy_timeout_s, live_probe
    def probe(self, group: Group) -> ProbeResult: return probe_serial((group,), self._availability, identify=_identify)
    def _availability(self, group: Group) -> dict:
        channel = group["channel"]
        try:
            root, _ = _execution_context(group, self._legacy_timeout_s, supervised=self._control is not None)
            executable = _custom_template(group)[0].format_map(dict(group) | {"project": str(root)}) if channel == "custom-cli" else channel
        except (KeyError, ValueError, TypeError, OSError, RuntimeError):
            return {"ok": False, "reason": _BAD_FIELD}
        if channel == "fake": return {"ok": self._fake_available(group), "reason": "fake_unavailable"}
        if os.name != "nt" and sys.platform != "linux": return {"ok": False, "reason": "process_tree_unsupported"}
        if channel == "dsh":
            try: return {"ok": bool(_dsh_workspace(root))}
            except (KeyError, ValueError, TypeError, OSError, RuntimeError, AttributeError): return {"ok": False, "reason": "bridge_unavailable"}
        if not (channel in ("agy", "codex", "custom-cli") and _direct_executable(executable, root) is not None):
            return {"ok": False, "reason": "executable_unavailable"}
        if not (self._live_probe and channel in ("codex", "custom-cli")): return {"ok": True}  # agy 只读模式必被命令权限拒，headless 无法探针；仍按可执行文件判可用
        if not _runner_accepts_env(self._runner): return {"ok": False, "reason": "runner_env_unsupported"}
        summary = self._live(group)
        return {"ok": summary["ok"], "latency_ms": summary["latency_ms"], "reason": summary["reason"] or "probe_failed"}
    def _live(self, group: Group) -> dict:
        seen = [0]
        root = Path(group["project"]).resolve()
        with round_temp_env(root, prefix="codist-probe-") as env:
            def once():
                seen[0] += 1; request = ExecRequest(f"probe-{_identify(group)[:12]}-{seen[0]}", _PROBE_PROMPT, Path(env["TEMP"]), read_only=True, env=env)
                started = time.monotonic(); result = self.execute(dict(group) | {"timeout_s": PROBE_TIMEOUT_S}, request)
                stderr = (read_bounded_file(result.stderr, root=request.log_dir, limit=4096) or b"").decode("utf-8", "replace")
                record_probe(_PROBE_LOG, channel=group["channel"], model=group["model"], group_id=_identify(group), attempt=seen[0], verdict="ok" if result.ok else "failed",
                             exit_code=result.exit_code, latency_ms=int((time.monotonic() - started) * 1000), excerpt=stderr)
                return {"ok": result.ok, "exit_code": result.exit_code, "stderr": stderr}
            return probe_with_retries(once)
    def execute(self, group: Group, request: ExecRequest) -> ExecResult:
        for attempt in range(3):
            if (result := self._execute_once(group, request)).error != CHANNEL_STARTUP_TRANSIENT or self._control is None or attempt == 2 or self._control.cancelled.wait(25): break
        return result
    def _execute_once(self, group: Group, request: ExecRequest) -> ExecResult:
        channel = group.get("channel")
        if (channel not in (*_NATIVE, "custom-cli", "fake") or not isinstance(request, ExecRequest) or not isinstance(request.request_id, str)
                or not request.request_id.strip() or not isinstance(request.prompt, str)
                or not isinstance(request.log_dir, Path) or type(request.read_only) is not bool): return ExecResult(False, "rejected", _BAD_FIELD)
        try:
            record = _ACTIVE_ROUNDS.get(id(env := request.env))
            if (record is not None or isinstance(env, _RoundEnv)) and (
                    record is None or record[0] is not env or type(env.kind) is not str or type(env.prefix) is not str or (env.kind, env.prefix) != record[1]): return ExecResult(False, "rejected", _BAD_FIELD)
            if env is not None:
                if not isinstance(env, Mapping): return ExecResult(False, "rejected", _BAD_FIELD)
                env = dict(env)
                if not all(isinstance(key, str) and key and "\0" not in key and isinstance(value, str) and "\0" not in value
                           for key, value in env.items()) or (channel != "fake" and not _runner_accepts_env(self._runner)): return ExecResult(False, "rejected", _BAD_FIELD)
            template = _custom_template(group) if channel == "custom-cli" else ()
            root, timeout = _execution_context(group, self._legacy_timeout_s, supervised=self._control is not None)
            request_hash = content_hash({"id": request.request_id, "prompt": request.prompt, "read_only": request.read_only,
                                         "group": _identify(dict(group) | {"project": str(root)})})
            text, agy_argv = request.prompt, ()
            if channel in ("agy", "codex"):
                fields = '"state":"succeeded" or "failed"' if channel == "agy" else '"result": the complete JSON object itself, not a string'
                text += f'\n\nFinish with a JSON receipt containing "request_hash":"{request_hash}" and {fields}.\n'
            if channel == "agy":
                agy_argv = _native_argv(group, request, root, root, root, request_hash, "", timeout)
                if (_AGY_WIN32 and len(subprocess.list2cmdline(
                        (_direct_executable("agy", root) or "agy", *agy_argv[1:])).encode("utf-16-le")) >= _AGY_MAX_CMD_BYTES):
                    raise ValueError("agy argv exceeds length limit")
        except (AttributeError, KeyError, ValueError, TypeError, OSError, RuntimeError):
            return ExecResult(False, "rejected", _BAD_FIELD)
        try:
            prefix = record[1][1] if record is not None else "codist-spool-"
            if channel == "fake": return ExecResult(True, "succeeded", exit_code=0, request_hash=request_hash)
            supplied = [Path(env[key]).resolve() for key in TEMP_ENV if env is not None and key in env]
            if any(path.is_relative_to(root) for path in supplied): return ExecResult(False, "rejected", _BAD_FIELD)
            parent = (supplied[0].parent if record is not None else supplied[0]) if supplied else external_temp(root)
        except (AttributeError, KeyError, OSError, TypeError, ValueError, RuntimeError):
            return ExecResult(False, "rejected", _BAD_FIELD)
        bridge_invoked, process, stdout, stderr = False, None, None, None
        try:
            logs = request.log_dir.resolve(strict=True) / f"channel-{uuid4().hex}"
            logs.mkdir()
            stdout, stderr = (logs / name for name in LOG_NAMES); workspace = _dsh_workspace(root) if channel == "dsh" else ""
            with tempfile.TemporaryDirectory(prefix=prefix, dir=parent) as directory:
                spool = Path(directory)
                if _runner_accepts_env(self._runner):
                    env = (os.environ.copy() if env is None else env) | dict.fromkeys(TEMP_ENV, str(spool))
                stdin, output = spool / "prompt.txt", spool / "output.json"
                values = dict(group) | {"project": str(root), "prompt_file": str(stdin), "output_file": str(output)}
                argv = (tuple(arg.format_map(values) for arg in template) if template else
                        agy_argv if channel == "agy" else _native_argv(group, request, root, stdin, output, request_hash, workspace, timeout))
                stdin.write_bytes(_agy_stdin_bytes(text) if channel == "agy" else text.encode("utf-8")); bridge_invoked = channel == "dsh"
                process = self._runner(argv, cwd=root, prompt_file=stdin, stdout=stdout, stderr=stderr, timeout=timeout,
                                       **({"env": env} if env is not None else {}))
                if not bridge_invoked: return _finished(channel, process, stdout, stderr, output, request_hash)
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
            for log in (stdout, stderr):
                if log is not None:
                    with suppress(OSError): log.open("xb").close()
            if not bridge_invoked or isinstance(exc, _ProcessNotStarted):
                terminal, reason = ("timed_out", "process_timeout") if isinstance(exc, subprocess.TimeoutExpired) else ("failed", "process_launch_failed")
                return ExecResult(False, terminal, reason, stdout=stdout, stderr=stderr, request_hash=request_hash,
                                  last_message=b"" if channel == "codex" else None)
            print("DSH prompt cleanup failed" if process else "DSH bridge result unavailable", file=sys.stderr)
        facts = {"exit_code": process.exit_code if process else None, "stdout": stdout, "stderr": stderr, "request_hash": request_hash}
        return ExecResult(False, TERMINAL_STATE_UNVERIFIABLE, TERMINAL_STATE_UNVERIFIABLE, **facts)
def _agy_startup_transient(stdout: Path, stderr: Path, output: Path) -> bool:
    logs = [read_bounded_file(path, root=path.parent) for path in (stdout, stderr)]
    if os.path.lexists(output) or any(raw is None or len(raw) > _MAX_RECORD_BYTES or any(token in raw for token in _AGY_DENIED) for raw in logs): return False
    if not any(re.fullmatch(rb'(?:error:\s*)?(?:failed to start conversation:\s*)?(?:Eligibility check failed: .+: EOF|backend returned an empty conversation id)', line.strip(), re.IGNORECASE) for raw in logs for line in raw.splitlines()): return False
    return all(isinstance(item, dict) and item.get("event") == "result" and isinstance(body := item.get("result"), dict) and body.get("conversation_id") == "" and body.get("status") == "ERROR" and body.get("num_turns") == 0 for item in _records(stdout, raw_non_json=True))
def _finished(channel, process, stdout, stderr, output, request_hash):
    facts = dict(exit_code=process.exit_code, stdout=stdout, stderr=stderr, request_hash=request_hash)
    if channel == "codex": facts["last_message"] = b""
    elif channel == "custom-cli":
        raw = b""
        if (stream := _open_safe(output, output.parent)) is not None:
            with stream, suppress(OSError): raw = stream.read1(_MAX_RECORD_BYTES + 1)
        facts.update({"output_error": "output_file_too_large"} if len(raw) > _MAX_RECORD_BYTES else {"output_bytes": raw})
    if process.timed_out: return ExecResult(False, "timed_out", "process_timeout", **facts)
    if channel == "agy" and process.exit_code and _agy_startup_transient(stdout, stderr, output): return ExecResult(False, "failed", CHANNEL_STARTUP_TRANSIENT, **facts)
    if channel in _NATIVE:
        state, receipt_hash, last_msg = None, "", None
        with suppress(OSError): state, receipt_hash, last_msg = _native_terminal(channel, stdout, stderr, output, request_hash)
        if state is None: return ExecResult(False, TERMINAL_STATE_UNVERIFIABLE, TERMINAL_STATE_UNVERIFIABLE, **facts)
        facts.update(session_terminal=state, receipt_hash=receipt_hash, last_message=last_msg if last_msg is not None else facts.get("last_message"))
    error = ("process_failed" if process.exit_code else "receipt_unverifiable" if channel == "codex" and not facts["receipt_hash"]
             else "session_failed" if facts.get("session_terminal") == "failed" else "")
    return ExecResult(not error, "failed" if error else "succeeded", error, **facts)
@dataclass(frozen=True, slots=True)
class Selection:
    probe: ProbeResult
    next_probe_at: datetime | None
    consecutive_failures: int
    business_rounds_used: int = 0
def select_with_backoff(groups: Sequence[Group], adapter: Adapter, *, now: datetime, consecutive_failures: int = 0) -> Selection:
    if type(consecutive_failures) is not int or consecutive_failures < 0 or now.utcoffset() is None:
        raise ValueError("expected an aware clock and a nonnegative probe failure count")
    def availability(group: Group) -> dict:
        attempt, = adapter.probe(group).attempts
        return {"ok": attempt.ok, "reason": attempt.reason, "latency_ms": attempt.latency_ms}
    result = probe_serial(groups, availability, identify=_identify)
    due = now + timedelta(seconds=RETRY_AFTER[consecutive_failures]) if (failed := result.actual_index is None) and consecutive_failures < len(RETRY_AFTER) else None
    return Selection(result, due, consecutive_failures + 1 if failed else 0)
def _safe_chain(path: Path, root: Path | None) -> bool:
    rep = lambda p: p.is_symlink() or (os.name == "nt" and bool(p.lstat().st_file_attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)))
    with suppress(OSError):
        if ".." in path.parts or rep(path): return False
        if root is None: return True
        target = root.resolve(strict=True)
        if not path.resolve().is_relative_to(target): return False
        cur = path
        while not rep(cur):
            if cur.resolve() == target: return True
            if cur.parent == cur: return False
            cur = cur.parent
    return False
def _open_safe(path: Path | None, root: Path | None):
    if path is None or not _safe_chain(path, root): return None
    with suppress(OSError):
        pre = path.lstat()
        if not stat.S_ISREG(pre.st_mode): return None
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
        with suppress(OSError):
            info = os.fstat(fd)
            if stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and (info.st_dev, info.st_ino) == (pre.st_dev, pre.st_ino) and _safe_chain(path, root): return os.fdopen(fd, "rb")
        with suppress(OSError): os.close(fd)
    return None
def read_bounded_file(path: Path | None, *, root: Path | None = None, limit: int = _MAX_RECORD_BYTES) -> bytes | None:
    if limit >= 0 and (stream := _open_safe(path, root)) is not None:
        with stream, suppress(OSError): return stream.read(limit + 1)
    return None
def _utf8_bytes(text: str) -> bytes | None:
    with suppress(UnicodeEncodeError): return text.encode("utf-8")
    return None
def _receipt_bytes(value: object) -> bytes | None:
    if isinstance(value, str): return _utf8_bytes(value) if value.strip() else None
    with suppress(UnicodeError, ValueError, TypeError, RecursionError):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8") if isinstance(value, dict) else None
    return None
def _content_text(value: object) -> str:
    return value if isinstance(value, str) else ("\n".join(p["text"] for p in value if isinstance(p, dict) and isinstance(p.get("text"), str)) if isinstance(value, list) else "")
def _codex_msg(rec: dict) -> str | None:
    if rec.get("type") == "item.completed" and isinstance(item := rec.get("item"), dict) and item.get("type") == "agent_message": return item["text"] if isinstance(item.get("text"), str) else ""
    return _content_text(rec.get("content") or rec.get("text")) if rec.get("type") == "message" and rec.get("role") == "assistant" else None
def _unwrap_codex_receipt(raw: bytes, *, source: str = "output_file", request_hash: str = "", receipt_hash: str = "") -> tuple[str, bytes]:
    with suppress(UnicodeError, ValueError, RecursionError):
        obj = json.loads(raw.decode("utf-8"))
        if isinstance(obj, dict) and set(obj) == {"request_hash", "result"}:
            if request_hash and obj["request_hash"] != request_hash:
                return f"{source}_receipt_mismatch", f"receipt_hash_mismatch expected={request_hash[:12]}".encode("utf-8")
            if (encoded := _receipt_bytes(obj["result"])) is None: return f"{source}_receipt_invalid", b"receipt_result_invalid"
            if receipt_hash and content_hash(obj) != receipt_hash:
                return f"{source}_receipt_mismatch", f"receipt_digest_mismatch expected={receipt_hash[:12]}".encode("utf-8")
            return ("output_receipt" if source == "output_file" else f"{source}_receipt"), encoded
    if receipt_hash:
        return f"{source}_receipt_mismatch", f"receipt_missing_expected={receipt_hash[:12]}".encode("utf-8")
    return source, raw
def read_channel_outputs(channel: str, result: ExecResult | None, *, root: Path | None = None, max_bytes: int = _MAX_RECORD_BYTES) -> tuple[tuple[str, bytes], ...]:
    if result is None or max_bytes < 0: return ()
    if result.last_message is not None: return (("verified_output", result.last_message),) if result.last_message.strip() else ()
    if channel == "custom-cli" and result.output_error: return ((result.output_error, b""),)
    if channel == "custom-cli" and (raw := result.output_bytes) and (len(raw) > max_bytes or raw.strip()): return (("output_file", raw[:max_bytes + 1]),)
    if result.stdout is None: return ()
    stdout, req_hash, rcpt_hash, trust_root = result.stdout, result.request_hash, result.receipt_hash, (root if root is not None else result.stdout.parent)
    if channel == "codex":
        last_msg, truncated, done, failed = "", False, False, False
        if stdout.exists():
            try:
                for rec in _records(stdout, root=trust_root):
                    if rec is None: truncated = True; break
                    if (rt := rec.get("type")) in ("turn.completed", "turn.failed"):
                        if done: return (("codex_duplicate_terminal", b"duplicate_terminal_event"),)
                        done, failed = True, rt == "turn.failed"
                    elif not done and (msg := _codex_msg(rec)) is not None: last_msg = msg
            except OSError: return (("stdout_read_error", b"stdout_io_error_during_scan"),)
        if truncated: return (("stdout_truncated", b"stdout_exceeded_scan_or_record_limit"),)
        if failed: return (("codex_turn_failed", b"codex_turn_failed"),)
        if (raw := read_bounded_file(stdout.with_name("output.json"), root=trust_root, limit=max_bytes)) and raw.strip():
            return (("output_file", raw),) if len(raw) > max_bytes else (_unwrap_codex_receipt(raw, request_hash=req_hash, receipt_hash=rcpt_hash),)
        if not last_msg.strip(): return ()
        if (encoded := _utf8_bytes(last_msg)) is None: return (("stdout_encoding_error", b"invalid_unicode_surrogate_in_stdout"),)
        return (("stdout_message", encoded),) if len(encoded) > max_bytes else (_unwrap_codex_receipt(encoded, source="stdout_message", request_hash=req_hash, receipt_hash=rcpt_hash),)
    if channel == "agy":
        result_text, assistant_text, result_has_field, truncated, done = "", "", False, False, False
        try:
            for item in _records(stdout, root=trust_root, raw_non_json=True):
                if item is None: truncated = True; break
                if isinstance(item, bytes):
                    if any(t in item for t in _AGY_DENIED): return (("agy_session_failed", b"agy_permission_denied"),)
                    continue
                if item.get("event") == "result" or item.get("type") == "result":
                    if done: return (("agy_duplicate_terminal", b"duplicate_terminal_result"),)
                    done, is_ev = True, item.get("event") == "result"
                    body = item.get("result") if is_ev else item
                    if not isinstance(body, (dict, str)) or (not is_ev and not isinstance(body, dict)): return (("agy_malformed_terminal", b"malformed_terminal_result"),)
                    if _agy_failed(item, body if isinstance(body, dict) else item, is_ev and isinstance(body, dict)): return (("agy_session_failed", b"agy_terminal_failed"),)
                    if isinstance(body, str) and is_ev: result_has_field, result_text = True, body
                    else:
                        keys = ("response", "text", "message") if is_ev else ("response", "result", "text")
                        if any(k in body for k in keys): result_has_field, result_text = True, next((t for k in keys if (t := _content_text(body.get(k))).strip()), "")
                elif not done and item.get("type") == "assistant":
                    assistant_text = _content_text(msg.get("content") if isinstance(msg := item.get("message"), dict) else item.get("content"))
        except OSError: return (("stdout_read_error", b"stdout_io_error_during_scan"),)
        if truncated: return (("stdout_truncated", b"stdout_exceeded_scan_or_record_limit"),)
        src, txt = (("agy_result", result_text) if result_has_field else ("agy_assistant", assistant_text))
        if not txt.strip(): return ()
        return ((f"{src}_encoding_error", b"invalid_unicode_surrogate_in_agy"),) if (encoded := _utf8_bytes(txt)) is None else ((src, encoded),)
    paths = (("output_file", stdout.with_name("output.json")), ("stdout", stdout)) if channel == "custom-cli" and result.output_bytes is None else (("stdout", stdout),)
    return next((((name, raw),) for name, path in paths if (raw := read_bounded_file(path, root=trust_root, limit=max_bytes)) and (name == "output_file" and len(raw) > max_bytes or raw.strip())), ())
def read_last_message(channel: str, result: ExecResult | None, *, root: Path | None = None, max_bytes: int = _MAX_RECORD_BYTES) -> bytes:
    return outputs[0][1] if (outputs := read_channel_outputs(channel, result, root=root, max_bytes=max_bytes)) else b""
def result_summary(result: ExecResult, *, root: Path | None = None, max_stderr: int = 160) -> str:
    parts = [f"terminal={result.terminal}", f"error={result.error or 'exec_failed'}", f"exit={result.exit_code}"]
    if (raw := read_bounded_file(result.stderr, root=(root if root is not None else (result.stderr.parent if result.stderr is not None else None)), limit=max_stderr * 4)) and (preview := " ".join(raw.decode("utf-8", errors="replace").split())[:max_stderr]):
        parts.append(f"stderr={preview!r}")
    return " ".join(parts)
_default = ChannelAdapter(live_probe=os.environ.get("CODIST_LIVE_PROBE") == "1")
probe = _default.probe
def execute(group: Group, request: ExecRequest) -> ExecResult: return _default.execute(group, request)
