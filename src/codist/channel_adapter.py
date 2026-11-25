"""Process-backed agent channels and serial, budget-free selection."""
from __future__ import annotations
import json, os, re, subprocess, sys, tempfile
from collections.abc import Callable, Sequence
from contextlib import ExitStack, suppress
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol
from . import process_tree as _process_tree
from .canonical import canonical_bytes, content_hash
from .channel_probe import Group, ProbeResult, probe_serial
from .process_tree import (ProcessResult, _LINUX_OWNER, _ProcessNotStarted, _before_spawn,
                           _direct_executable, _linux_process, _windows_process, run_process)
from .review_channel import MAX_WALL_S, RETRY_AFTER
_FIELDS = frozenset({"provider", "model", "effort", "project", "prompt_file", "output_file"})
_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")
_BAD_FIELD, TERMINAL_STATE_UNVERIFIABLE = "E_FIELD_OUT_OF_RANGE", "terminal_state_unverifiable"
_NATIVE, _MAX_RECORD_BYTES = ("agy", "codex", "dsh"), 1024 * 1024
_DSH_BRIDGE = Path(__file__).resolve().parents[2] / "scripts" / "dispatch_session.py"
_IDENTITY = ("channel", "provider", "model", "effort", "project", "timeout_s", "priority", "argv")
_AGY_MAX_PROMPT, _AGY_MAX_CMD_BYTES, _AGY_WIN32 = 30000, 65534, os.name == "nt"
_AGY_DENIED = (b"auto-denied", b'required the "command" permission')
@dataclass(frozen=True, slots=True)
class ExecRequest:
    request_id: str
    prompt: str
    log_dir: Path
    read_only: bool = False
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
class Adapter(Protocol):
    def probe(self, group: Group) -> ProbeResult: ...
    def execute(self, group: Group, request: ExecRequest) -> ExecResult: ...
def _identify(group: Group) -> str: return content_hash({key: group[key] for key in _IDENTITY if key in group})
def _custom_template(group: Group) -> tuple[str, ...]:
    argv = group.get("argv")
    if (not isinstance(argv, (list, tuple)) or not argv or not argv[0]
            or any(not isinstance(arg, str) or "\0" in arg for arg in argv)):
        raise ValueError("expected nonempty argv")
    remainder = _PLACEHOLDER.sub(lambda match: "" if match[1] in _FIELDS else match[0], "\0".join(argv))
    if "{" in remainder or "}" in remainder or {"prompt_file", "output_file"} & set(_PLACEHOLDER.findall(argv[0])):
        raise ValueError("invalid argv placeholder")
    return tuple(argv)
def _dsh_workspace(root: Path) -> str:
    home = Path(os.environ["DSH_HOME"])
    if not os.environ.get("DSH_WEB_URL") or not (_DSH_BRIDGE.is_file() and (home / ".credentials.yaml").is_file()):
        raise ValueError("DSH host unavailable")
    workspaces = _read_object(home / "storages" / "workspace.json")["tables"]["workspaces"]
    workspace, = (key for key, value in workspaces.items() if isinstance(value, dict)
                  and isinstance(value.get("path"), str) and str(Path(value["path"])) == str(root))
    if not workspace:
        raise ValueError("empty DSH workspace ID")
    return workspace
def _default_runner(argv: tuple[str, ...], *, cwd: Path, prompt_file: Path, stdout: Path,
                    stderr: Path, timeout: int) -> ProcessResult:
    return _process_tree._run_tree(argv, cwd=cwd, prompt_file=prompt_file, stdout=stdout,
                                   stderr=stderr, timeout=timeout, windows=_windows_process, linux=_linux_process)
def _native_argv(group: Group, request: ExecRequest, root: Path, prompt: Path, output: Path,
                 request_hash: str, workspace: str, text: str, timeout: int | None) -> tuple[str, ...]:
    channel, provider, model, effort = (group[k] for k in ("channel", "provider", "model", "effort"))
    if channel == "agy":
        schema = {"type": "object", "additionalProperties": False, "required": ["request_hash", "state"],
                  "properties": {"request_hash": {"type": "string", "const": request_hash},
                                 "state": {"enum": ["succeeded", "failed"]}}}
        mode = (("--mode", "plan", "--sandbox") if request.read_only
                else ("--mode", "accept-edits", "--dangerously-skip-permissions", "--add-dir", str(root)))
        timeout_args = () if timeout is None else ("--print-timeout", f"{timeout}s")
        return ("agy", "--output-format", "stream-json", "--model", model, "--effort", effort, *mode,
                *timeout_args, "--json-schema", canonical_bytes(schema).decode(), f"--print={text}")
    if channel == "codex":
        return ("codex", "--ask-for-approval", "never", "exec", "--json", "--ephemeral",
                "--model", model, "-c", f"model_provider={json.dumps(provider)}",
                "-c", f"model_reasoning_effort={json.dumps(effort)}", "--sandbox",
                "read-only" if request.read_only else "workspace-write", "--cd", str(root),
                "--output-last-message", str(output), "-")
    return (sys.executable, str(_DSH_BRIDGE), "new", "--title", "Codist channel request", "--prompt-file", str(prompt),
            "--workspace", workspace, "--provider", provider, "--model", model, "--effort", effort)
def _records(path: Path, *, raw_non_json: bool = False):
    with path.open("rb") as stream:
        while raw := stream.readline(_MAX_RECORD_BYTES + 1):
            if len(raw) > _MAX_RECORD_BYTES:
                while raw and not raw.endswith(b"\n"):
                    raw = stream.readline(_MAX_RECORD_BYTES + 1)
                if raw_non_json:
                    yield None
                continue
            line = ""
            try:
                line = raw.decode("utf-8-sig") if raw_non_json else raw
                record = json.loads(line)
            except (ValueError, RecursionError) as exc:
                if raw_non_json and ((nul := b"\0" in raw) or (bad := any(t in raw for t in _AGY_DENIED)) or not isinstance(exc, json.JSONDecodeError) or line.lstrip().startswith("{")):
                    yield None if nul else (raw if bad else None)
                continue
            if isinstance(record, dict):
                yield record
            elif raw_non_json:
                yield raw
def _read_object(path: Path) -> dict:
    with path.open("rb") as stream:
        body = stream.read(_MAX_RECORD_BYTES + 1)
    if len(body) > _MAX_RECORD_BYTES or not isinstance(value := json.loads(body), dict):
        raise ValueError("expected a bounded JSON object")
    return value
def _has_denied(path: Path) -> bool:
    tail = b""
    with path.open("rb") as stream:
        while chunk := stream.read(65536):
            buf = tail + chunk
            if any(token in buf for token in _AGY_DENIED):
                return True
            tail = buf[-64:]
    return False
def _native_terminal(channel: str, stdout: Path, stderr: Path, output: Path, request_hash: str) -> tuple[str | None, str]:
    if channel == "agy":
        if _has_denied(stderr):
            return "failed", ""
        terminal, denied, truncated = None, False, False
        for item in _records(stdout, raw_non_json=True):
            if item is None:
                truncated = True
            elif isinstance(item, bytes):
                denied = denied or any(token in item for token in _AGY_DENIED)
            elif item.get("type") == "result" or item.get("event") == "result":
                if terminal is not None:
                    return None, ""
                terminal = item
        if denied:
            return "failed", ""
        is_event = terminal is not None and terminal.get("event") == "result"
        body = None if truncated or terminal is None else (terminal.get("result") if is_event else terminal)
        if not isinstance(body, dict):
            return None, ""
        if (any(obj.get("is_error") is True or obj.get("denied_actions") or obj.get("error") for obj in (body, terminal))
                or (body.get("status") != "SUCCESS" if is_event else body.get("status") not in (None, "SUCCESS"))):
            return "failed", ""
        receipt = body.get("structured_output")
        if (isinstance(receipt, dict) and set(receipt) == {"request_hash", "state"}
                and receipt["request_hash"] == request_hash and receipt["state"] in ("succeeded", "failed")):
            return receipt["state"], content_hash(receipt)
        return None, ""
    records = (record for record in _records(stdout) if record.get("type") in ("turn.completed", "turn.failed"))
    terminal = next(records, None)
    if terminal is None or next(records, None) is not None:
        return None, ""
    state = "failed" if terminal["type"] == "turn.failed" else "succeeded"
    try:
        receipt = _read_object(output)
        if (set(receipt) == {"request_hash", "result"} and receipt["request_hash"] == request_hash
                and isinstance(receipt["result"], str) and receipt["result"].strip()):
            return state, content_hash(receipt)
    except (OSError, ValueError, RecursionError):
        pass
    return state, ""
def _execution_context(group: Group, legacy_timeout_s: int | None, *, supervised: bool = False) -> tuple[Path, int | None]:
    root = Path(group["project"]).resolve(strict=True)
    timeout = (None if supervised else legacy_timeout_s) if group["timeout_s"] is None else group["timeout_s"]
    bad_timeout = (timeout is not None and (type(timeout) is not int or timeout <= 0)) if supervised else (type(timeout) is not int or timeout <= 0)
    if (not root.is_dir() or bad_timeout
            or any(not isinstance(group[key], str) or "\0" in group[key] for key in ("provider", "model", "effort"))):
        raise ValueError("invalid project, timeout or identity")
    return root, timeout
class ChannelAdapter:
    def __init__(self, *, runner: Callable[..., ProcessResult] | None = None,
                 fake_available: Callable[[Group], bool] = lambda group: True,
                 legacy_timeout_s: int | None = MAX_WALL_S,
                 control: _process_tree.TreeControl | None = None):
        if control is not None and not isinstance(control, _process_tree.TreeControl):
            raise TypeError("control must be a TreeControl")
        bound = getattr(runner, "__self__", None) if getattr(runner, "__func__", None) is _process_tree.TreeControl.runner else None
        self._control = control if control is not None else (bound if isinstance(bound, _process_tree.TreeControl) else None)
        self._runner = (self._control.runner if self._control is not None else _default_runner) if runner is None else runner
        self._fake_available, self._legacy_timeout_s = fake_available, legacy_timeout_s
    def probe(self, group: Group) -> ProbeResult: return probe_serial((group,), self._availability, identify=_identify)
    def _availability(self, group: Group) -> dict:
        channel = group["channel"]
        try:
            root, _ = _execution_context(group, self._legacy_timeout_s, supervised=self._control is not None)
            executable = _custom_template(group)[0].format_map(dict(group) | {"project": str(root)}) if channel == "custom-cli" else channel
        except (KeyError, ValueError, TypeError, OSError, RuntimeError):
            return {"ok": False, "reason": _BAD_FIELD}
        if channel == "fake":
            return {"ok": self._fake_available(group), "reason": "fake_unavailable"}
        if os.name != "nt" and sys.platform != "linux":
            return {"ok": False, "reason": "process_tree_unsupported"}
        if channel == "dsh":
            try:
                return {"ok": bool(_dsh_workspace(root))}
            except (KeyError, ValueError, TypeError, OSError, RuntimeError, AttributeError):
                return {"ok": False, "reason": "bridge_unavailable"}
        return {"ok": (channel in ("agy", "codex", "custom-cli") and _direct_executable(executable, root) is not None),
                "reason": "executable_unavailable"}
    def execute(self, group: Group, request: ExecRequest) -> ExecResult:
        channel = group.get("channel")
        if (channel not in (*_NATIVE, "custom-cli", "fake") or not isinstance(request, ExecRequest) or not isinstance(request.request_id, str)
                or not request.request_id.strip() or not isinstance(request.prompt, str)
                or not isinstance(request.log_dir, Path) or type(request.read_only) is not bool):
            return ExecResult(False, "rejected", _BAD_FIELD)
        try:
            template = _custom_template(group) if channel == "custom-cli" else ()
            root, timeout = _execution_context(group, self._legacy_timeout_s, supervised=self._control is not None)
            request_hash = content_hash({"id": request.request_id, "prompt": request.prompt, "read_only": request.read_only,
                                         "group": _identify(dict(group) | {"project": str(root)})})
            text, agy_argv = request.prompt, ()
            if channel in ("agy", "codex"):
                fields = '"state":"succeeded" or "failed"' if channel == "agy" else '"result": a nonempty string'
                text += f'\n\nFinish with a JSON receipt containing "request_hash":"{request_hash}" and {fields}.\n'
            if channel == "agy":
                agy_argv = _native_argv(group, request, root, root, root, request_hash, "", text, timeout)
                if (len(request.prompt) > _AGY_MAX_PROMPT or (_AGY_WIN32 and len(subprocess.list2cmdline(
                        (_direct_executable("agy", root) or "agy", *agy_argv[1:])).encode("utf-16-le")) >= _AGY_MAX_CMD_BYTES)):
                    raise ValueError("agy prompt exceeds length limit")
        except (KeyError, ValueError, TypeError, OSError, RuntimeError):
            return ExecResult(False, "rejected", _BAD_FIELD)
        if channel == "fake":
            return ExecResult(True, "succeeded", exit_code=0, request_hash=request_hash)
        bridge_invoked, process, stdout, stderr = False, None, None, None
        try:
            workspace = _dsh_workspace(root) if channel == "dsh" else ""
            spool = Path(tempfile.mkdtemp(prefix="channel-", dir=request.log_dir.resolve(strict=True)))
            stdin, output, stdout, stderr = (spool / name for name in ("prompt.txt", "output.json", "stdout.log", "stderr.log"))
            values = dict(group) | {"project": str(root), "prompt_file": str(stdin), "output_file": str(output)}
            argv = (tuple(arg.format_map(values) for arg in template) if template else
                    agy_argv if channel == "agy" else _native_argv(group, request, root, stdin, output, request_hash, workspace, text, timeout))
            stdin.write_bytes(text.encode("utf-8"))
            with ExitStack() as cleanup:
                cleanup.callback(stdin.unlink)
                bridge_invoked = channel == "dsh"
                try:
                    process = self._runner(argv, cwd=root, prompt_file=stdin, stdout=stdout, stderr=stderr, timeout=timeout)
                except _ProcessNotStarted:
                    bridge_invoked = False
                    raise
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, subprocess.TimeoutExpired) as exc:
            if not bridge_invoked:
                terminal, reason = ("timed_out", "process_timeout") if isinstance(exc, subprocess.TimeoutExpired) else ("failed", "process_launch_failed")
                return ExecResult(False, terminal, reason, stdout=stdout, stderr=stderr, request_hash=request_hash)
            print("DSH prompt cleanup failed" if process else "DSH bridge result unavailable", file=sys.stderr)
        facts = {"exit_code": process.exit_code if process else None, "stdout": stdout, "stderr": stderr, "request_hash": request_hash}
        if bridge_invoked:
            return ExecResult(False, TERMINAL_STATE_UNVERIFIABLE, TERMINAL_STATE_UNVERIFIABLE, **facts)
        if process.timed_out:
            return ExecResult(False, "timed_out", "process_timeout", **facts)
        if channel in _NATIVE:
            state, receipt_hash = None, ""
            with suppress(OSError):
                state, receipt_hash = _native_terminal(channel, stdout, stderr, output, request_hash)
            if state is None:
                return ExecResult(False, TERMINAL_STATE_UNVERIFIABLE, TERMINAL_STATE_UNVERIFIABLE, **facts)
            facts.update(session_terminal=state, receipt_hash=receipt_hash)
        error = ("process_failed" if process.exit_code else
                 "receipt_unverifiable" if channel == "codex" and not facts["receipt_hash"] else
                 "session_failed" if facts.get("session_terminal") == "failed" else "")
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
    failed = result.actual_index is None
    due = now + timedelta(seconds=RETRY_AFTER[consecutive_failures]) if failed and consecutive_failures < len(RETRY_AFTER) else None
    return Selection(result, due, consecutive_failures + 1 if failed else 0)
_default = ChannelAdapter()
probe = _default.probe
def execute(group: Group, request: ExecRequest) -> ExecResult: return _default.execute(group, request)
