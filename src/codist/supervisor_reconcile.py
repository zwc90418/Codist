"""崩溃在途派发纯域对账（domain 层，纯数据判定：无磁盘/子进程 IO、无系统探测回调、无墙钟）。"""
from __future__ import annotations

import json, math, re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import PureWindowsPath
from typing import Any

from . import ledger_core, ledger_shapes, ledger_time_view
from .canonical import canonical_bytes, sha256_hex

RECONCILE_REASON = "supervisor_interrupted"
RETRY_AFTER_S = (900, 3600, 10800)
PROCESS_STATES = frozenset({"alive", "dead", "unknown"})
TERMINAL_STATES = frozenset({
    "ready_to_accept", "max_rounds_reached", "argue_pending", "propose_pending",
    "channel_deferred", "failed", "timed_out",
})
ENVELOPE_KEYS = frozenset({"run_id", "terminal_state", "duration_s", "receipt_path", "report_path", "suggested_action"})
ENVELOPE_OPTIONAL = frozenset({"dispatch_id", "notes", "evidence"})
INFLIGHT_ALLOWED_KEYS = frozenset({"dispatch_id", "run_id", "pid", "inbox_dir"})
_SAFE_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_TASK_TARGET_RE = re.compile(r"DRW-\d+/(T\d+)\Z")
_TERMINAL_OUTCOME_MAP: dict[str, tuple[str, int | None, str | None, int | None, str | None]] = {
    "ready_to_accept": ("returned", 0, None, None, None),
    "max_rounds_reached": ("returned", 0, None, None, None),
    "argue_pending": ("returned", 0, None, None, None),
    "propose_pending": ("returned", 0, None, None, None),
    "timed_out": ("timeout", None, None, 1, None),
    "failed": ("error", None, "crash", 2, None),
    "channel_deferred": ("error", None, "provider_overload", 3, None),
}


class ReconcileError(ValueError):
    """对账输入或信封校验失败；默认使用闭集错误码（如 E_TYPE_MISMATCH）。"""

    def __init__(self, code: str, path: str, message: str) -> None:
        self.code, self.path, self.message = code, path, message
        super().__init__(f"{code}: {path}: {message}")


@dataclass(frozen=True, slots=True)
class OrphanDispatch:
    dispatch_id: str; started_seq: int; started_at: str; target: str | None = None; task_id: str | None = None; run_id: str | None = None; channel: str | None = None


@dataclass(frozen=True, slots=True)
class InflightMeta:
    dispatch_id: str; run_id: str | None = None; pid: int | None = None; inbox_dir: str | None = None


@dataclass(frozen=True, slots=True)
class EnvelopeSnapshot:
    run_id: str; path: str; raw_bytes: bytes; file_id: tuple[int, int] | None = None


@dataclass(frozen=True, slots=True)
class FoldState:
    in_flight: tuple[OrphanDispatch, ...]
    attempts_by_task: dict[str, int]
    backoff_tier_by_task: dict[str, int]
    ended_ids: frozenset[str]
    reconciled_ids: frozenset[str]


@dataclass(frozen=True, slots=True)
class ReconcileAction:
    kind: str; dispatch_id: str; run_id: str; event_type: str | None; event_at: str | None
    obj: dict[str, str] | None; payload: dict[str, Any] | None
    archive_patch: bool; patch_relpath: str | None; reason: str


@dataclass(frozen=True, slots=True)
class ReconcileSummary:
    orphans_found: int; ended_recorded: int; reconciled_recorded: int; kept_running: int; patches_archived: tuple[str, ...]


def validate_safe_token(value: object, path: str, *, code: str = "E_TYPE_MISMATCH") -> str:
    """校验单段 ASCII 文件名安全标识，禁止路径分隔、..、尾点与 Windows 保留名。"""
    if not isinstance(value, str) or _SAFE_TOKEN.fullmatch(value) is None or ".." in value or value.endswith("."):
        raise ReconcileError(code, path, f"invalid identifier token {value!r}")
    if PureWindowsPath(f"{value}.json").is_reserved() or PureWindowsPath(value).is_reserved():
        raise ReconcileError(code, path, f"reserved filename token {value!r}")
    return value


def validate_rel_posix_dir(value: object, path: str, *, code: str = "E_TYPE_MISMATCH") -> str:
    """校验项目内相对 POSIX 目录路径：逐段拒绝盘符、冒号、锚点、. / ..、保留名及尾部点/空格。"""
    if type(value) is not str or not value or "\0" in value or "\\" in value or value.startswith("/"):
        raise ReconcileError(code, path, f"invalid relative POSIX directory {value!r}")
    for part in value.split("/"):
        if part in ("", ".", "..") or ":" in part or part.endswith((" ", ".")):
            raise ReconcileError(code, path, f"invalid path segment {part!r} in {value!r}")
        wp = PureWindowsPath(part)
        if wp.drive or wp.root or wp.is_reserved():
            raise ReconcileError(code, path, f"disallowed Windows path segment {part!r} in {value!r}")
    return value

def normalize_process_state(raw: object) -> str:
    """将可注入探测器返回归一化为 alive / dead / unknown（异常或非法值归 unknown）。"""
    if type(raw) is bool:
        return "alive" if raw else "dead"
    return raw if isinstance(raw, str) and raw in PROCESS_STATES else "unknown"

def assemble_worktree_patch(staged: bytes, unstaged: bytes, untracked: bytes) -> bytes:
    """按 staged / unstaged / untracked 三段分别封存二进制补丁，避免暂存与未暂存相消归零。"""
    sections: list[bytes] = []
    for label, data in ((b"staged", staged), (b"unstaged", unstaged), (b"untracked", untracked)):
        if data:
            sections.append(b"# codist-reconcile-section: " + label + b"\n" + data + (b"" if data.endswith(b"\n") else b"\n"))
    return b"".join(sections)

def _parse_iso_aware(value: object, path: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ReconcileError("E_FIELD_OUT_OF_RANGE", path, "expected ISO-8601 timestamp with timezone")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError as exc:
        raise ReconcileError("E_FIELD_OUT_OF_RANGE", path, "expected ISO-8601 timestamp with timezone") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ReconcileError("E_FIELD_OUT_OF_RANGE", path, "timestamp must include timezone")
    return parsed

def _reject_non_finite(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant {token!r}")

def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result

def _parse_json_dict(raw_bytes: bytes, path: str) -> dict[str, Any]:
    if not isinstance(raw_bytes, (bytes, bytearray)):
        raise ReconcileError("E_TYPE_MISMATCH", path, "raw_bytes must be bytes")
    try:
        data = json.loads(bytes(raw_bytes).decode("utf-8"), parse_constant=_reject_non_finite, object_pairs_hook=_unique_object)
    except (UnicodeError, ValueError) as exc:
        raise ReconcileError("E_TYPE_MISMATCH", path, f"corrupt or truncated JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ReconcileError("E_TYPE_MISMATCH", path, "expected a JSON object")
    return data

def _check_canonical_payload(payload: Mapping[str, Any], path: str) -> None:
    try:
        encoded = canonical_bytes(dict(payload))
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ReconcileError("E_TYPE_MISMATCH", path, f"payload cannot be canonicalized as UTF-8 JSON: {exc}") from exc
    if len(encoded) > ledger_core.MAX_PAYLOAD_BYTES:
        raise ReconcileError("E_TYPE_MISMATCH", path, f"payload exceeds {ledger_core.MAX_PAYLOAD_BYTES} bytes")


def parse_done_envelope(raw_bytes: bytes, *, expected_run_id: str | None = None, expected_dispatch_id: str | None = None, path: str = "/run/inbox") -> dict[str, Any]:
    """严格解析并校验 DoneEnvelope 原始字节；截断/坏类型/超大数/缺键/未知键/不可 UTF-8 编码均报 E_TYPE_MISMATCH。"""
    data = _parse_json_dict(raw_bytes, path)
    missing, extra = sorted(ENVELOPE_KEYS - set(data)), sorted(set(data) - ENVELOPE_KEYS - ENVELOPE_OPTIONAL)
    if missing or extra:
        raise ReconcileError("E_TYPE_MISMATCH", path, f"envelope keys mismatch: missing={missing}, extra={extra}")
    run_id = validate_safe_token(data["run_id"], f"{path}/run_id", code="E_TYPE_MISMATCH")
    if expected_run_id is not None and run_id != expected_run_id:
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/run_id", f"envelope run_id {run_id!r} != {expected_run_id!r}")
    if "dispatch_id" in data or expected_dispatch_id is not None:
        did = validate_safe_token(data.get("dispatch_id"), f"{path}/dispatch_id")
        if expected_dispatch_id is not None and did != expected_dispatch_id:
            raise ReconcileError("E_TYPE_MISMATCH", f"{path}/dispatch_id", "envelope belongs to another dispatch")
    if "notes" in data and (not isinstance(data["notes"], list) or any(not isinstance(note, str) for note in data["notes"])):
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/notes", "expected a list of messages")
    if "evidence" in data and (not isinstance(data["evidence"], dict) or any(
            key not in {"audit", "receipt", "report"} or not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None
            for key, value in data["evidence"].items())):
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/evidence", "invalid evidence sha256")
    terminal_state = data["terminal_state"]
    if type(terminal_state) is not str or terminal_state not in TERMINAL_STATES:
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/terminal_state", f"invalid terminal_state {terminal_state!r}")
    duration_s = data["duration_s"]
    if type(duration_s) not in (int, float):
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/duration_s", "duration_s must be finite non-negative number")
    try:
        dur_float = float(duration_s)
    except OverflowError as exc:
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/duration_s", "duration_s overflows finite float") from exc
    if not math.isfinite(dur_float) or dur_float < 0:
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/duration_s", "duration_s must be finite non-negative number")
    for field in ("receipt_path", "report_path"):
        value = data[field]
        if value is not None and (type(value) is not str or not value.strip() or "\0" in value):
            raise ReconcileError("E_TYPE_MISMATCH", f"{path}/{field}", f"{field} must be null or non-empty string")
    suggested = data["suggested_action"]
    if type(suggested) is not str or not suggested.strip() or "\0" in suggested:
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/suggested_action", "suggested_action must be non-empty string")
    _check_canonical_payload(data, path)
    return data


def parse_inflight_meta(raw_bytes: bytes, *, expected_dispatch_id: str, path: str = "/run/supervisor/inflight") -> InflightMeta:
    """解析可选在途元数据（dispatch_id -> run_id / pid / inbox_dir）；格式损坏 fail-closed 报 E_TYPE_MISMATCH。"""
    data = _parse_json_dict(raw_bytes, path)
    extra = sorted(set(data) - INFLIGHT_ALLOWED_KEYS)
    if "dispatch_id" not in data or extra:
        raise ReconcileError("E_TYPE_MISMATCH", path, f"inflight metadata keys mismatch: extra={extra}")
    dispatch_id = validate_safe_token(data["dispatch_id"], f"{path}/dispatch_id", code="E_TYPE_MISMATCH")
    if dispatch_id != expected_dispatch_id:
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/dispatch_id", f"inflight dispatch_id {dispatch_id!r} != {expected_dispatch_id!r}")
    run_id = None if data.get("run_id") is None else validate_safe_token(data["run_id"], f"{path}/run_id", code="E_TYPE_MISMATCH")
    pid = data.get("pid")
    if pid is not None and (type(pid) is not int or pid <= 0):
        raise ReconcileError("E_TYPE_MISMATCH", f"{path}/pid", "pid must be null or a positive integer")
    inbox_dir = None if data.get("inbox_dir") is None else validate_rel_posix_dir(data["inbox_dir"], f"{path}/inbox_dir", code="E_TYPE_MISMATCH")
    return InflightMeta(dispatch_id=dispatch_id, run_id=run_id, pid=pid, inbox_dir=inbox_dir)


def serialize_inflight_meta(meta: InflightMeta) -> bytes:
    """将已校验的在途关联记录序列化为规范 JSON 字节，供派发端与恢复端共享同一契约。"""
    body: dict[str, Any] = {"dispatch_id": validate_safe_token(meta.dispatch_id, "/dispatch_id", code="E_FIELD_OUT_OF_RANGE")}
    if meta.run_id is not None:
        body["run_id"] = validate_safe_token(meta.run_id, "/run_id", code="E_FIELD_OUT_OF_RANGE")
    if meta.pid is not None:
        if type(meta.pid) is not int or meta.pid <= 0:
            raise ReconcileError("E_FIELD_OUT_OF_RANGE", "/pid", "pid must be a positive integer")
        body["pid"] = meta.pid
    if meta.inbox_dir is not None:
        body["inbox_dir"] = validate_rel_posix_dir(meta.inbox_dir, "/inbox_dir", code="E_FIELD_OUT_OF_RANGE")
    return canonical_bytes(body) + b"\n"


def inbox_rel_parts(meta: InflightMeta | None) -> tuple[str, ...]:
    return tuple(meta.inbox_dir.split("/")) if (meta is not None and meta.inbox_dir is not None) else ("run", "inbox")


def patch_relpath(dispatch_id: str) -> str:
    return f"run/supervisor/patches/{validate_safe_token(dispatch_id, '/dispatch_id', code='E_FIELD_OUT_OF_RANGE')}.patch"


def candidate_run_ids(dispatch_id: str, meta: InflightMeta | None) -> tuple[str, ...]:
    return (meta.run_id,) if (meta is not None and meta.run_id is not None) else tuple(dict.fromkeys((dispatch_id.lower(), dispatch_id)))


def _task_id_from_request(payload: Mapping[str, Any]) -> str | None:
    if isinstance(task_id := payload.get("task_id"), str) and task_id.strip():
        return task_id
    if isinstance(target := payload.get("target"), str) and (match := _TASK_TARGET_RE.fullmatch(target.strip())) is not None:
        return match.group(1)
    return None


def _task_key(requested: Mapping[str, Any] | None, dispatch_id: str) -> str:
    if requested is not None:
        for field in ("target", "task_id"):
            if isinstance(value := requested.get(field), str) and value.strip():
                return value.strip()
    return dispatch_id


def fold_dispatch_states(events: Iterable[Mapping[str, Any]]) -> FoldState:
    """按 seq 升序纯函数折叠派发生命周期（REQ-172 / AC-198）。``dispatch.reconciled`` 仅关闭在途，免 attempts/退避。"""
    ordered = sorted(events, key=lambda ev: int(ev.get("seq", 0)))
    requested: dict[str, Mapping[str, Any]] = {}
    in_flight: dict[str, OrphanDispatch] = {}
    attempts_by_task: dict[str, int] = {}
    backoff_tier_by_task: dict[str, int] = {}
    ended_ids: set[str] = set()
    reconciled_ids: set[str] = set()
    max_tier = len(RETRY_AFTER_S)
    for event in ordered:
        event_type = event.get("type")
        if not isinstance(event_type, str) or event_type not in ledger_core.DISPATCH_EVENT_TYPES:
            continue
        actor, payload = event.get("actor"), event.get("payload")
        if not isinstance(actor, Mapping) or actor.get("role") not in ledger_core.allowed_roles(event_type) or not isinstance(payload, Mapping):
            continue
        dispatch_id = payload.get("dispatch_id")
        if not isinstance(dispatch_id, str) or not dispatch_id.strip():
            continue
        if event_type == ledger_core.DISPATCH_REQUESTED:
            requested[dispatch_id] = payload
        elif event_type == ledger_core.DISPATCH_STARTED:
            req = requested.get(dispatch_id)
            target, runner = (req.get("target") if (req and isinstance(req.get("target"), str)) else None), (req or {}).get("runner", {})
            in_flight[dispatch_id] = OrphanDispatch(dispatch_id, int(event.get("seq", 0)), str(event.get("at", "")), target, _task_id_from_request(req) if req else None, runner.get("run_id"), runner.get("channel"))
        elif event_type == ledger_core.DISPATCH_ENDED:
            in_flight.pop(dispatch_id, None)
            ended_ids.add(dispatch_id)
            key = _task_key(requested.get(dispatch_id), dispatch_id)
            attempts_by_task[key] = attempts_by_task.get(key, 0) + int(payload.get("excerpt", {}).get("reason") != "E_PROGRESS_STALE")
            backoff_tier_by_task[key] = 0 if payload.get("outcome") == "returned" else min(backoff_tier_by_task.get(key, 0) + 1, max_tier)
        elif event_type == ledger_core.DISPATCH_DEFERRED:
            key = _task_key(requested.get(dispatch_id), dispatch_id)
            backoff_tier_by_task[key] = min(backoff_tier_by_task.get(key, 0) + 1, max_tier)
        elif event_type == ledger_core.DISPATCH_RECONCILED:
            in_flight.pop(dispatch_id, None)
            reconciled_ids.add(dispatch_id)
    orphans = tuple(sorted(in_flight.values(), key=lambda item: (item.started_seq, item.dispatch_id)))
    return FoldState(orphans, attempts_by_task, backoff_tier_by_task, frozenset(ended_ids), frozenset(reconciled_ids))

def find_orphans(events: Iterable[Mapping[str, Any]]) -> tuple[OrphanDispatch, ...]: return fold_dispatch_states(events).in_flight

def ended_payload_from_envelope(
    orphan: OrphanDispatch, envelope: Mapping[str, Any], *, envelope_path: str, raw_bytes: bytes, file_id: tuple[int, int] | None = None,
) -> dict[str, Any]:
    """把已校验的 DoneEnvelope 映射为合法且可规范 UTF-8 编码的 dispatch.ended payload。"""
    terminal = str(envelope["terminal_state"])
    outcome, exit_code, error_class, tier, blocked_code = _TERMINAL_OUTCOME_MAP[terminal]
    assert outcome in ledger_shapes.DISPATCH_OUTCOMES
    excerpt: dict[str, Any] = {
        "envelope_path": envelope_path, "envelope_sha256": sha256_hex(bytes(raw_bytes)),
        "suggested_action": str(envelope["suggested_action"]), "terminal_state": terminal,
    }
    if file_id is not None: excerpt["envelope_file_id"] = [file_id[0], file_id[1]]
    payload: dict[str, Any] = {
        "dispatch_id": orphan.dispatch_id, "outcome": outcome, "exit_code": exit_code,
        "error_class": error_class, "tier": tier, "blocked_code": blocked_code, "excerpt": excerpt,
    }
    if envelope["receipt_path"] is not None: payload["receipt"] = str(envelope["receipt_path"])
    if envelope["report_path"] is not None: payload["review"] = str(envelope["report_path"])
    if orphan.task_id is not None: payload["task_id"] = orphan.task_id
    ledger_core.validate_payload(ledger_core.DISPATCH_ENDED, payload); _check_canonical_payload(payload, envelope_path)
    return payload
def reconciled_payload(dispatch_id: str) -> dict[str, str]:
    payload = {"dispatch_id": dispatch_id, "reason": RECONCILE_REASON}
    ledger_core.validate_payload(ledger_core.DISPATCH_RECONCILED, payload); _check_canonical_payload(payload, f"/dispatch/{dispatch_id}")
    return payload
def _prior_envelope_claims(events: Iterable[Mapping[str, Any]]) -> dict[tuple[str, Any], str]:
    claims: dict[tuple[str, Any], str] = {}
    for ev in events:
        if ev.get("type") != ledger_core.DISPATCH_ENDED: continue
        actor, payload = ev.get("actor"), ev.get("payload")
        if not isinstance(actor, Mapping) or actor.get("role") not in ledger_core.allowed_roles(ledger_core.DISPATCH_ENDED) or not isinstance(payload, Mapping): continue
        did, ex = payload.get("dispatch_id"), payload.get("excerpt")
        if not isinstance(did, str) or not did.strip() or not isinstance(ex, Mapping): continue
        if isinstance(ep := ex.get("envelope_path"), str) and ep: claims[("path", ep.replace("\\", "/"))] = did
        fid, sha = ex.get("envelope_file_id"), ex.get("envelope_sha256")
        if isinstance(fid, (list, tuple)) and len(fid) == 2 and type(fid[0]) is int and type(fid[1]) is int and isinstance(sha, str) and sha:
            claims[("fid_sha", (fid[0], fid[1], sha))] = did
    return claims
class SupervisorReconcile:
    """崩溃在途对账纯域权威：纯数据输入，三支判定（有信封补 ended / 明确死进程补 reconciled / 存活或未知等待）。"""
    @staticmethod
    def fold(events: Iterable[Mapping[str, Any]]) -> FoldState: return fold_dispatch_states(events)
    def plan_startup(self, history: list[dict], at: datetime, *, envelopes: Mapping[str, EnvelopeSnapshot],
                     inflight: Mapping[str, InflightMeta], process_states: Mapping[str, str]) -> tuple[ReconcileAction, ...]:
        visible = ledger_time_view.visible_prefix(history, at)
        return self.plan(visible, envelopes=envelopes, inflight=inflight, process_states=process_states,
                         reconcile_at=at.isoformat(), defer_early=True, physical=history)
    def plan(
        self, events: Iterable[Mapping[str, Any]], *, envelopes: Mapping[str, EnvelopeSnapshot],
        reconcile_at: str, inflight: Mapping[str, InflightMeta] | None = None, process_states: Mapping[str, str] | None = None,
        defer_early: bool = False, closed_on_disk: frozenset[str] = frozenset(), physical: list[dict] | None = None,
    ) -> tuple[ReconcileAction, ...]:
        at_dt, ev_list = _parse_iso_aware(reconcile_at, "/reconcile_at"), list(events)
        folded, meta_map, states = fold_dispatch_states(ev_list), inflight or {}, process_states or {}
        prior_claimed, batch_claimed = _prior_envelope_claims(ev_list), {}
        actions: list[ReconcileAction] = []
        for orphan in folded.in_flight:
            state, _ = ledger_time_view.classify_suffix(physical or (), ev_list, same_write=lambda row: row["type"] in (ledger_core.DISPATCH_ENDED, ledger_core.DISPATCH_RECONCILED) and row["payload"].get("dispatch_id") == orphan.dispatch_id, relevant=lambda row: False)
            if state != "clear" or orphan.dispatch_id in closed_on_disk:
                continue
            started_dt = _parse_iso_aware(orphan.started_at, f"/dispatch/{orphan.dispatch_id}/started_at")
            if ledger_time_view.is_before(at_dt, started_dt):
                raise ReconcileError("E_FIELD_OUT_OF_RANGE", f"/dispatch/{orphan.dispatch_id}/reconcile_at", "reconcile_at must not precede dispatch.started.at")
            meta = meta_map.get(orphan.dispatch_id)
            expected_ids = (orphan.run_id,) if orphan.run_id is not None else candidate_run_ids(orphan.dispatch_id, meta)
            if (snap := envelopes.get(orphan.dispatch_id)) is not None:
                norm_path = snap.path.replace("\\", "/")
                batch_keys: list[tuple[str, Any]] = [("path", norm_path)]
                prior_keys: list[tuple[str, Any]] = [("path", norm_path)]
                if snap.file_id is not None:
                    if not (isinstance(snap.file_id, tuple) and len(snap.file_id) == 2 and type(snap.file_id[0]) is int and type(snap.file_id[1]) is int):
                        raise ReconcileError("E_TYPE_MISMATCH", snap.path, "invalid envelope file_id")
                    batch_keys.append(("fid", snap.file_id))
                    if isinstance(snap.raw_bytes, (bytes, bytearray)): prior_keys.append(("fid_sha", (snap.file_id[0], snap.file_id[1], sha256_hex(bytes(snap.raw_bytes)))))
                for table, keys in ((prior_claimed, prior_keys), (batch_claimed, batch_keys)):
                    for ck in keys:
                        if (owner := table.get(ck)) is not None and owner != orphan.dispatch_id:
                            raise ReconcileError("E_TYPE_MISMATCH", snap.path, f"envelope {snap.path!r} already claimed by {owner} (conflict with {orphan.dispatch_id})")
                for ck in batch_keys: batch_claimed[ck] = orphan.dispatch_id
                if snap.run_id not in expected_ids:
                    raise ReconcileError("E_TYPE_MISMATCH", f"{snap.path}/run_id", f"snapshot run_id {snap.run_id!r} not in expected {expected_ids!r}")
                parsed = parse_done_envelope(snap.raw_bytes, expected_run_id=snap.run_id, expected_dispatch_id=orphan.dispatch_id if orphan.run_id else None, path=snap.path)
                if parsed.get("dispatch_id", orphan.dispatch_id) != orphan.dispatch_id: raise ReconcileError("E_TYPE_MISMATCH", f"{snap.path}/dispatch_id", "envelope belongs to another dispatch")
                try: ended_dt = started_dt + timedelta(seconds=float(parsed["duration_s"]))
                except OverflowError as exc: raise ReconcileError("E_TYPE_MISMATCH", f"{snap.path}/duration_s", "envelope duration_s overflows datetime range") from exc
                if ledger_time_view.is_before(at_dt, ended_dt) and not defer_early:
                    raise ReconcileError("E_TYPE_MISMATCH", f"{snap.path}/duration_s", "envelope duration_s exceeds elapsed time until reconcile_at")
                if ledger_time_view.is_before(at_dt, ended_dt): continue
                payload = ended_payload_from_envelope(orphan, parsed, envelope_path=snap.path, raw_bytes=snap.raw_bytes, file_id=snap.file_id)
                actions.append(ReconcileAction("record_ended", orphan.dispatch_id, str(parsed["run_id"]), ledger_core.DISPATCH_ENDED, ended_dt.isoformat(), {"kind": "dispatch", "id": orphan.dispatch_id}, payload, False, None, f"envelope:{parsed['terminal_state']}"))
                continue
            state = states.get(orphan.dispatch_id, "unknown")
            if state not in PROCESS_STATES:
                raise ReconcileError("E_FIELD_OUT_OF_RANGE", f"/dispatch/{orphan.dispatch_id}/process_state", f"invalid process state {state!r}")
            if state == "dead" and orphan.channel != "dsh":
                actions.append(ReconcileAction("record_reconciled", orphan.dispatch_id, expected_ids[0], ledger_core.DISPATCH_RECONCILED, at_dt.isoformat(), {"kind": "dispatch", "id": orphan.dispatch_id}, reconciled_payload(orphan.dispatch_id), True, patch_relpath(orphan.dispatch_id), RECONCILE_REASON))
            else:
                actions.append(ReconcileAction("keep_running", orphan.dispatch_id, expected_ids[0], None, None, None, None, False, None, f"process_{state}"))
        return tuple(actions)
