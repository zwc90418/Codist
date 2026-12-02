"""Shared read-only review transport: group selection, execution, fallback, and bounded candidate delivery.

Budget boundary:
- Adapter scan budget (stream/record scanning) is enforced by the injected ``TransportIO`` reader.
- Candidate answer budget (``max_bytes``) is passed to ``TransportIO.read_outputs`` / ``read_file``
  and strictly enforced by ``run_readonly`` before invoking ``decode(raw)``.
"""
from __future__ import annotations

import hashlib
import ntpath
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Any

from . import channel_probe, review_lenses

MAX_GROUPS = channel_probe.MAX_GROUPS
_SIMULATED_CHANNELS = frozenset({"fake"})


@dataclass(frozen=True, slots=True)
class TransportIO:
    """Adapter operations injected by the caller so review_transport stays free of channel_adapter imports."""

    execute: Callable[..., Any]
    request: Callable[..., Any]
    read_outputs: Callable[..., tuple[Sequence[tuple[str, bytes]], Sequence[str]]]
    read_file: Callable[..., bytes | None]
    summarize_error: Callable[..., str]
    probe_fallback: Callable[[Mapping[str, Any]], Any] | None = None


@dataclass(frozen=True, slots=True)
class TransportAttempt:
    attempt: int
    group_index: int
    priority: int | None
    channel: str
    provider: str
    model: str
    effort: str
    read_only: str
    request_hash: str
    receipt_hash: str
    terminal: str
    exit_code: int | None
    ok: bool
    answer_sha256: str | None = None
    source: str = ""
    error: str = ""
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {name: getattr(self, name) for name in self.__slots__}


@dataclass(frozen=True, slots=True)
class TransportResult:
    ok: bool
    answer: Any
    raw: bytes | None
    source: str
    proof: dict[str, Any] | None
    attempts: tuple[TransportAttempt, ...]
    failures: tuple[dict[str, Any], ...]
    fallback_probes: tuple[dict[str, Any], ...]
    summary: str = ""
    simulated_attempts: tuple[TransportAttempt, ...] = ()


def _trim_utf8(text: Any, max_bytes: int) -> str:
    raw = " ".join(str(text).split()).encode("utf-8", errors="replace")
    return raw.decode("utf-8") if len(raw) <= max_bytes else raw[:max_bytes].decode("utf-8", errors="ignore")


def _channel_view(channel: Mapping[str, Any], index: int) -> dict[str, Any]:
    return {
        "name": str(channel.get("name") or f"group-{index + 1}"),
        "kind": str(channel.get("kind") or ""),
        "provider": str(channel.get("provider") or ""),
        "model": str(channel.get("model") or ""),
        "effort": str(channel.get("effort") or ""),
        "priority": channel.get("priority"),
        "timeout_s": channel.get("timeout_s"),
    }


def _is_windows_reserved(name: str) -> bool:
    isreserved = getattr(ntpath, "isreserved", None)
    return bool(isreserved(name)) if callable(isreserved) else PureWindowsPath(name).is_reserved()


def _is_blank_bytes(raw: bytes) -> bool:
    if not raw.strip():
        return True
    try:
        return not raw.decode("utf-8-sig").strip()
    except UnicodeDecodeError:
        return False


def _validate_answer_file(answer_file: str | None) -> None:
    if answer_file is None:
        return
    if not isinstance(answer_file, str) or not answer_file:
        raise ValueError("answer_file must be a non-empty plain filename")
    if (
        "/" in answer_file or "\\" in answer_file or ":" in answer_file or "\0" in answer_file
        or answer_file in (".", "..") or answer_file.endswith((" ", "."))
    ):
        raise ValueError("answer_file must be a plain filename without separators, drive, or colon")
    if _is_windows_reserved(answer_file):
        raise ValueError(f"answer_file uses reserved device name: {answer_file!r}")


def _chosen_kind(probe_result: Mapping[str, Any]) -> str:
    if not isinstance(probe_result, dict):
        return ""
    actual = probe_result.get("actual_group")
    return actual.get("kind", "") if isinstance(actual, dict) else ""


def readonly_proof(group: Mapping[str, Any], index: int) -> dict[str, Any]:
    argv = group.get("argv", ())
    switches = {b for a, b in zip(argv, (*argv[1:], "")) if a in ("-s", "--sandbox")}
    switches.update(arg.partition("=")[2] for arg in argv if arg.startswith("--sandbox="))
    proof = (
        "argv" if switches == {"read-only"} or (not switches and "--read-only" in argv)
        else "declared" if not switches and group.get("read_only") is True else None
    )
    if not proof or group.get("channel") == "dsh":
        raise review_lenses.LensError(
            review_lenses.INVALID, "/reviewer/channel",
            "组缺可用的只读执行凭据；给支持只读的组配置 read_only: true 或只读 argv",
        )
    return {"provider": group["provider"], "model": group["model"], "group_index": index, "read_only": proof}


def plan_readonly(
    groups: Sequence[Mapping[str, Any]], probe_result: Mapping[str, Any],
) -> tuple[list[tuple[int, Mapping[str, Any], dict[str, Any] | None]], int, bool]:
    primary_group, primary_proof = review_lenses.readonly_group(groups, probe_result)
    primary_idx = primary_proof["group_index"]
    chosen_kind = _chosen_kind(probe_result)
    primary_rank = (primary_group.get("priority", 10**9), primary_idx)
    ordered: list[tuple[int, Mapping[str, Any], dict[str, Any] | None]] = [(primary_idx, primary_group, primary_proof)] + [
        (i, g, None) for i, g in sorted(enumerate(groups), key=lambda it: (it[1].get("priority", 10**9), it[0]))
        if i != primary_idx and (g.get("priority", 10**9), i) > primary_rank
    ]
    pure_fixture = chosen_kind == "fixture" and all(g.get("channel") == "fake" for _, g, _ in ordered)
    return (ordered[:1] if pure_fixture else ordered), primary_idx, pure_fixture


def is_pure_fixture(groups: Sequence[Mapping[str, Any]], probe_result: Mapping[str, Any]) -> bool:
    """Return True iff probe_result is a dict selecting a fixture whose planned groups are all fake."""
    if _chosen_kind(probe_result) != "fixture":
        return False
    return plan_readonly(groups, probe_result)[2]


def _update_fallback_probe(
    probe_result: Mapping[str, Any], primary_idx: int, idx: int, group: Mapping[str, Any],
    channel_name: str, failures: list[dict[str, Any]], fb_probes: list[dict[str, Any]], log_tag: str,
) -> None:
    if isinstance(probe_result, dict):
        probe_result.setdefault("initial_group_index", primary_idx)
        probe_result.setdefault("initial_group", probe_result.get("actual_group"))
        probe_result["actual_group_index"] = idx
        probe_result["actual_group"] = {
            **_channel_view({**group, "kind": channel_name}, idx),
            "group_id": channel_probe.group_id({
                "vendor": str(group.get("provider") or ""), "model": str(group.get("model") or ""),
                "effort": str(group.get("effort") or ""), "channel": channel_name,
            }),
        }
        probe_result["fallback"] = failures[:MAX_GROUPS]
        if fb_probes:
            probe_result["fallback_probes"] = fb_probes[:MAX_GROUPS]
    print(
        f"[{log_tag}] fallback to priority={group.get('priority')} {channel_name}/{group.get('model')} "
        f"after {len(failures)} failed channel(s): {failures[-1]['reason']}",
        file=sys.stderr,
    )


def run_readonly(
    groups: Sequence[Mapping[str, Any]], probe_result: Mapping[str, Any],
    prompt: str | Callable[[str, str], str], decode: Callable[[bytes], tuple[Any, str]],
    io: TransportIO, *, answer_file: str | None = None,
    max_bytes: int = review_lenses.MAX_ANSWER_BYTES, log_tag: str = "review_channel",
) -> TransportResult:
    """Run read-only channel execution with priority fallback, candidate byte budget, and real exit tracking."""
    if type(max_bytes) is not int or max_bytes < 1:
        raise ValueError("max_bytes must be a positive integer")
    if not callable(prompt) and not isinstance(prompt, str):
        raise TypeError("prompt must be str or callable")
    if not isinstance(io, TransportIO):
        raise TypeError("io must be a TransportIO instance")
    _validate_answer_file(answer_file)
    ordered, primary_idx, _ = plan_readonly(groups, probe_result)
    attempts: list[TransportAttempt] = []
    simulated_attempts: list[TransportAttempt] = []
    failures: list[dict[str, Any]] = []
    fb_probes: list[dict[str, Any]] = []

    def _record_fail(idx: int, grp: Mapping[str, Any], reason: str) -> None:
        failures.append({
            "group_index": idx, "priority": grp.get("priority"),
            "channel": _trim_utf8(str(grp.get("channel") or ""), 32),
            "provider": _trim_utf8(str(grp.get("provider") or ""), 48),
            "model": _trim_utf8(str(grp.get("model") or ""), 64),
            "reason": _trim_utf8(reason, 180),
        })

    def _record_attempt(
        idx: int, grp: Mapping[str, Any], proof: Mapping[str, Any], exec_res: Any, *,
        simulated: bool, **extra: Any,
    ) -> None:
        target = simulated_attempts if simulated else attempts
        raw_exit = None if simulated else getattr(exec_res, "exit_code", None)
        target.append(TransportAttempt(
            attempt=len(target) + 1, group_index=idx, priority=grp.get("priority"),
            channel=str(grp.get("channel") or ""), provider=str(grp.get("provider") or ""),
            model=str(grp.get("model") or ""), effort=str(grp.get("effort") or ""),
            read_only=str(proof.get("read_only") or ""),
            request_hash=str(getattr(exec_res, "request_hash", "") or ""),
            receipt_hash=str(getattr(exec_res, "receipt_hash", "") or ""),
            exit_code=raw_exit if type(raw_exit) is int else None, **extra,
        ))

    for idx, group, proof in ordered:
        channel_name = str(group.get("channel") or "")
        is_simulated = channel_name in _SIMULATED_CHANNELS
        if proof is None:
            try:
                proof = readonly_proof(group, idx)
            except review_lenses.LensError as exc:
                _record_fail(idx, group, f"只读校验未过：{exc.detail}")
                continue
            if io.probe_fallback is not None:
                probe_att = io.probe_fallback(group)
                fb_probes.append({
                    "group_index": idx, "name": f"group-{idx + 1}", "config_source": "agents",
                    "provider": _trim_utf8(str(group.get("provider") or ""), 48),
                    "model": _trim_utf8(str(group.get("model") or ""), 64),
                    "ok": probe_att.ok, "latency_ms": probe_att.latency_ms, "reason": probe_att.reason,
                })
                if not probe_att.ok:
                    _record_fail(idx, group, f"回退探针失败：{probe_att.reason or 'probe_failed'}")
                    continue
        with tempfile.TemporaryDirectory(prefix="codist-review-") as directory:
            log_dir = Path(directory).resolve()
            fname = answer_file or "answer.json"
            path = log_dir / fname
            if path.parent != log_dir or path.name != fname:
                raise ValueError("answer_file must resolve directly under temporary log_dir")
            prompt_text = prompt(channel_name, str(path)) if callable(prompt) else prompt
            if not isinstance(prompt_text, str):
                raise TypeError("prompt must produce a str")
            req = io.request(log_dir.name, prompt_text, log_dir, read_only=True)
            try:
                exec_result = io.execute(group, req)
            except subprocess.TimeoutExpired as exc:
                t_val = exc.timeout if isinstance(exc.timeout, (int, float)) and type(exc.timeout) is not bool else None
                detail = f"执行失败：terminal=timed_out error=process_timeout exit=None{f' timeout={t_val}' if t_val is not None else ''}"
                _record_attempt(
                    idx, group, proof, None, simulated=is_simulated,
                    terminal="timed_out", ok=False, error="process_timeout", reason=detail,
                )
                _record_fail(idx, group, detail)
                continue
            except OSError as exc:
                detail = f"执行失败：terminal=failed error=process_launch_failed exit=None ({type(exc).__name__})"
                _record_attempt(
                    idx, group, proof, None, simulated=is_simulated,
                    terminal="failed", ok=False, error="process_launch_failed", reason=detail,
                )
                _record_fail(idx, group, detail)
                continue
            if exec_result is None and not is_simulated:
                detail = "执行失败：missing_exec_result"
                _record_attempt(
                    idx, group, proof, None, simulated=False,
                    terminal="failed", ok=False, error="missing_exec_result", reason=detail,
                )
                _record_fail(idx, group, detail)
                continue
            exec_term = getattr(exec_result, "terminal", None) if exec_result is not None else None
            if exec_result is not None:
                exec_ok = getattr(exec_result, "ok", None)
                if exec_ok is False:
                    exec_err = getattr(exec_result, "error", None)
                    err_code = exec_err if isinstance(exec_err, str) else ""
                    term_str = exec_term if isinstance(exec_term, str) else ""
                    raw_exit = getattr(exec_result, "exit_code", None)
                    fixed_pair = (
                        ("timed_out", "process_timeout") if (err_code == "process_timeout" or term_str == "timed_out")
                        else ("failed", "process_launch_failed") if err_code == "process_launch_failed"
                        else None
                    )
                    if fixed_pair is not None:
                        fixed_term, fixed_err = fixed_pair
                        exit_str = str(raw_exit) if not is_simulated and type(raw_exit) is int else "None"
                        detail = f"执行失败：terminal={fixed_term} error={fixed_err} exit={exit_str}"
                        _record_attempt(
                            idx, group, proof, exec_result, simulated=is_simulated,
                            terminal=fixed_term, ok=False, error=fixed_err, reason=detail,
                        )
                    elif (
                        not all(hasattr(exec_result, attr) for attr in ("terminal", "error", "exit_code", "stderr"))
                        or not term_str or not isinstance(exec_err, str)
                        or not (raw_exit is None or type(raw_exit) is int)
                        or not isinstance(getattr(exec_result, "stderr", None), (Path, type(None)))
                    ):
                        detail = "执行失败：invalid_exec_result"
                        _record_attempt(
                            idx, group, proof, exec_result, simulated=is_simulated,
                            terminal=term_str or "invalid_result", ok=False,
                            error="invalid_exec_result", reason=detail,
                        )
                    else:
                        detail = f"执行失败：{io.summarize_error(exec_result, root=log_dir)}"
                        _record_attempt(
                            idx, group, proof, exec_result, simulated=is_simulated,
                            terminal=term_str, ok=False, error=err_code or "exec_failed",
                            reason=_trim_utf8(detail, 180),
                        )
                    _record_fail(idx, group, detail)
                    continue
                if not is_simulated and (exec_ok is not True or exec_term != "succeeded"):
                    detail = "执行失败：invalid_exec_result"
                    _record_attempt(
                        idx, group, proof, exec_result, simulated=False,
                        terminal=exec_term if isinstance(exec_term, str) and exec_term else "invalid_result",
                        ok=False, error="invalid_exec_result", reason=detail,
                    )
                    _record_fail(idx, group, detail)
                    continue
            raw_candidates, read_diags = io.read_outputs(channel_name, exec_result, root=log_dir, max_bytes=max_bytes)
            candidates = list(raw_candidates)
            diags = list(read_diags)
            if answer_file and channel_name not in ("codex", "agy") and (
                file_raw := io.read_file(path, root=log_dir, limit=max_bytes)
            ) is not None:
                candidates.append((answer_file, file_raw))
            non_empty_candidate = False
            for source, raw in candidates:
                if len(raw) > max_bytes:
                    non_empty_candidate = True
                    diags.append(f"{source}: bytes={len(raw)} 超过上限({max_bytes}B)")
                    continue
                if _is_blank_bytes(raw):
                    continue
                non_empty_candidate = True
                decoded, problem = decode(raw)
                if decoded is not None:
                    _record_attempt(
                        idx, group, proof, exec_result, simulated=is_simulated,
                        terminal="succeeded" if not is_simulated else str(exec_term or "succeeded"),
                        ok=True, answer_sha256=hashlib.sha256(raw).hexdigest(), source=source,
                    )
                    if failures:
                        proof = {**proof, "fallback_from": [item["group_index"] for item in failures]}
                        _update_fallback_probe(probe_result, primary_idx, idx, group, channel_name, failures, fb_probes, log_tag)
                    return TransportResult(
                        True, decoded, raw, source, proof,
                        tuple(attempts), tuple(failures), tuple(fb_probes),
                        simulated_attempts=tuple(simulated_attempts),
                    )
                diags.append(f"{source}: {problem}")
            fail_reason = "；".join(diags[:2]) if diags else (f"无通道输出且未写入 {answer_file}(0B)" if answer_file else "无通道输出(0B)")
            term = "invalid_answer" if non_empty_candidate else ("channel_diagnostic" if diags else "empty_output")
            err = "decode_failed" if non_empty_candidate else ("channel_diagnostic" if diags else "empty_output")
            _record_attempt(
                idx, group, proof, exec_result, simulated=is_simulated,
                terminal=term, ok=False, error=err, reason=_trim_utf8(fail_reason, 180),
            )
            _record_fail(idx, group, fail_reason)
    if isinstance(probe_result, dict) and fb_probes:
        probe_result["fallback_probes"] = fb_probes[:MAX_GROUPS]
    summary = "；".join(f"[priority={it['priority']} {it['channel']}/{it['provider']}/{it['model']}] {it['reason']}" for it in failures)
    return TransportResult(
        False, None, None, "", None,
        tuple(attempts), tuple(failures), tuple(fb_probes), summary,
        simulated_attempts=tuple(simulated_attempts),
    )
