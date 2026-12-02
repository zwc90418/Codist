"""可替换督导判断接口、离线确定性假实现、REQ-08 fold 重试退避与单动作 tick 纯域判定（domain 层，零 IO/零墙钟）。"""
from __future__ import annotations
import json, math, re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Literal, Protocol, runtime_checkable
from zoneinfo import ZoneInfo
from . import codes, deferred_resume, flow_model, ledger_core, ledger_shapes, next_model, plan_model, supervisor_queue, supervisor_reconcile
from .canonical import canonical_bytes, content_hash, sha256_hex
from .declarations import drawing_hash

SCHEMA, DRY_RUN_SCHEMA, JUDGE_TZ = "codist/supervisor-judge@1", "codist/supervisor-dry-run@1", ZoneInfo("Asia/Shanghai")
BACKOFF_SECONDS: tuple[int, ...] = (900, 3600, 10800)  # REQ-08: 15m / 1h / 3h
MIN_TICK_INTERVAL_S, MAX_DRY_RUN_TICKS, MAX_ROUND_TICKS, FIELD_RANGE = 2, 1000, 1000, "E_FIELD_OUT_OF_RANGE"
JUDGE_ACTION_KINDS: tuple[str, ...] = ("adjudicate_finding", "insert_repair", "pause_stop", "select_channel", "sign_drawing", "escalate")
_ACTION_SET = frozenset(JUDGE_ACTION_KINDS)
FORBIDDEN_WRITE_KEYS = frozenset({"direct_write", "write_ledger", "ledger_append", "ledger_write", "raw_event", "raw_events", "ledger_events", "mutate_ledger", "mutate_state", "ledger_handle", "write_handle", "bypass_code", "append_event"})
FORBIDDEN_JUDGE_ATTRS = frozenset({"ledger", "ledger_store", "write_ledger", "append_event", "ledger_writer", "write_handle", "store", "append", "commit"})
_DRAWING_ID_RE, _TARGET_RE = re.compile(r"^DRW-[0-9]+\Z"), re.compile(r"^(DRW-[0-9]+)/(T[0-9]+)\Z")
_CAPABILITY_REF_RE, _SHA256_RE = re.compile(r"^operator@[^:\s]+:\S.*\Z"), re.compile(r"^[0-9a-f]{64}\Z")
_FAILED_TERMINALS = frozenset({"failed", "timed_out", "channel_deferred"})
REDISPATCH_LIST = ("dispatch", "M9", "redispatch-list.json")
REDISPATCH_PATH = "/" + "/".join(REDISPATCH_LIST)
Category = Literal["business_reject", "input_error"]

class JudgeError(ValueError):
    """结构化判断接口与单动作 tick 校验拒绝错误（固定错误码与分类）。"""
    def __init__(self, code: str, path: str, detail: str, kind: Category = "business_reject") -> None:
        self.code, self.path, self.detail, self.kind = code, path, detail, kind
        self.fix = codes.OTHER_CODES[code]["fix"] if code in codes.OTHER_CODES else (codes.CODES[code].fix if code in codes.CODES else "")
        super().__init__(f"{code}: {path}: {detail}")
    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "fix": self.fix, "kind": self.kind, "message": self.detail, "ok": False, "path": self.path}

def _check_aware(value: object, path: str = "/now") -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise JudgeError(FIELD_RANGE, path, "injected timezone-aware clock is required", "input_error")
    return value
def _parse_iso_aware(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip(): return None
    try: parsed = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
    except ValueError: return None
    return parsed if parsed.tzinfo is not None and parsed.utcoffset() is not None else None
def _non_empty_line(value: object, path: str, *, kind: Category = "business_reject") -> str:
    if type(value) is not str or not value.strip() or any(ch in value for ch in ("\r", "\n", "\0")):
        raise JudgeError(FIELD_RANGE, path, "expected a non-empty single-line string", kind)
    return value.strip()
def _freeze_value(value: Any) -> Any:
    if isinstance(value, Mapping): return MappingProxyType({str(k): _freeze_value(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))})
    return tuple(_freeze_value(item) for item in value) if isinstance(value, (list, tuple)) else value
def _thaw_value(value: Any) -> Any:
    if isinstance(value, Mapping): return {str(k): _thaw_value(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    return [_thaw_value(item) for item in value] if isinstance(value, (list, tuple)) else value
def _scan_forbidden_keys(value: Any, path: str) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if type(key) is not str: raise JudgeError(FIELD_RANGE, path, "payload keys must be strings", "business_reject")
            if key.casefold() in FORBIDDEN_WRITE_KEYS: raise JudgeError(FIELD_RANGE, f"{path}/{key}", f"direct ledger-write field {key!r} is forbidden in JudgeAction", "business_reject")
            _scan_forbidden_keys(item, f"{path}/{key}")
    elif isinstance(value, (list, tuple)):
        for idx, item in enumerate(value): _scan_forbidden_keys(item, f"{path}/{idx}")
def _ordered_events(events: Sequence[Mapping[str, Any]], *, now: datetime) -> list[Mapping[str, Any]]:
    cutoff, filtered = _check_aware(now), []
    for ev in events:
        if not isinstance(ev, Mapping) or type(seq := ev.get("seq")) is not int or seq < 1: continue
        if (moment := _parse_iso_aware(ev.get("at"))) is None or moment > cutoff: continue
        etype, actor = ev.get("type"), ev.get("actor")
        if isinstance(etype, str) and etype in ledger_core.EVENT_TYPES and (not isinstance(actor, Mapping) or actor.get("role") not in ledger_core.allowed_roles(etype)): continue
        filtered.append(ev)
    filtered.sort(key=lambda item: int(item["seq"]))
    return filtered
def _events_digest(ordered: Sequence[Mapping[str, Any]]) -> str:
    return sha256_hex(canonical_bytes([{"actor": _thaw_value(ev.get("actor")), "at": ev.get("at"), "object": _thaw_value(ev.get("object")), "payload": _thaw_value(ev.get("payload")), "seq": ev.get("seq"), "type": ev.get("type")} for ev in ordered]))
def _task_key_for_event(event: Mapping[str, Any], requested: Mapping[str, Mapping[str, Any]]) -> str:
    payload = event.get("payload") if isinstance(event.get("payload"), Mapping) else {}
    obj = event.get("object") if isinstance(event.get("object"), Mapping) else {}
    did = payload.get("dispatch_id")
    if isinstance(did, str) and (req := requested.get(did)) is not None:
        for name in ("target", "task_id"):
            if isinstance(val := req.get(name), str) and val.strip(): return val.strip()
    for name in ("target", "task_id"):
        if isinstance(val := payload.get(name), str) and val.strip():
            drw = payload.get("drawing_id")
            return f"{drw.strip()}/{val.strip()}" if name == "task_id" and isinstance(drw, str) and drw.strip() and "/" not in val else val.strip()
    if obj.get("kind") == "task" and isinstance(oid := obj.get("id"), str) and oid.strip(): return oid.strip()
    return did.strip() if isinstance(did, str) and did.strip() else "unknown"
def _is_ended_ok(payload: Mapping[str, Any]) -> bool:
    outcome = payload.get("outcome")
    if outcome == "ok": return True
    if outcome != "returned": return False
    excerpt = payload.get("excerpt") if isinstance(payload.get("excerpt"), Mapping) else {}
    return excerpt.get("terminal_state") not in _FAILED_TERMINALS and payload.get("error_class") is None and payload.get("exit_code") in (None, 0)
def _matching_drawing_grant(ordered: Sequence[Mapping[str, Any]], drawing_id: str, revision: int, capability_ref: str, moment: datetime) -> Mapping[str, Any] | None:
    """消费账本既有有效、未撤销且用途为 STAGE_CONFIRMATION 的 operator 图纸授权（与 supervisor_queue.stage_grant 同口径）。"""
    ref_parts = capability_ref.rsplit(":", 1)
    if len(ref_parts) != 2 or ref_parts[1] != supervisor_queue.STAGE_CONFIRMATION: return None
    identity = {"kind": "drawing", "id": drawing_id, "revision": revision}
    revoked = {(ev.get("cause_seq"), p.get("capability_ref")) for ev in ordered if ev.get("type") == "grant.revoked" and isinstance(p := ev.get("payload"), Mapping)}
    for ev in reversed(ordered):
        if ev.get("type") != "grant.recorded" or not isinstance(p := ev.get("payload"), Mapping): continue
        auth = p.get("authorization")
        if auth != capability_ref or p.get("object") != identity: continue
        if any(seq == ev.get("seq") or ref == auth for seq, ref in revoked): continue
        ev_at, exp_at = _parse_iso_aware(ev.get("at")), _parse_iso_aware(p.get("expires_at"))
        if ev_at is not None and exp_at is not None and ev_at <= moment < exp_at: return ev
    return None

@dataclass(frozen=True, slots=True)
class RetryState:
    """REQ-08 连续失败退避与本轮 attempts 纯折叠状态（与 REQ-179 累计阶梯显式区分）。"""
    task_key: str; attempts: int; consecutive_failures: int; backoff_tier: int; backoff_seconds: int
    last_failure_at: str | None; next_retry_at: str | None; retry_ready: bool; wait_seconds: int
    def to_dict(self) -> dict[str, Any]: return {"attempts": self.attempts, "backoff_seconds": self.backoff_seconds, "backoff_tier": self.backoff_tier, "consecutive_failures": self.consecutive_failures, "last_failure_at": self.last_failure_at, "next_retry_at": self.next_retry_at, "retry_ready": self.retry_ready, "task_key": self.task_key, "wait_seconds": self.wait_seconds}
@dataclass(frozen=True, slots=True)
class JudgeContext:
    """传给可替换 Judge 的只读不可变上下文快照（绝不携带账本写句柄或回调）。"""
    tick: int; at: str; stage: str; active_drawing: str | None; current_task: str | None; task_state: str | None; head_seq: int
    in_flight: tuple[str, ...] = (); retry: RetryState | None = None; pending_drawings: tuple[str, ...] = ()
    signals: tuple[Mapping[str, Any], ...] = (); available_channels: tuple[str, ...] = (); candidate_drawing: Mapping[str, Any] | None = None
@dataclass(frozen=True, slots=True)
class JudgeAction:
    """Judge 唯一允许输出的结构化动作申请；无任何落账方法。"""
    kind: str; target: str; reason: str; payload: Mapping[str, Any] = field(default_factory=dict)
    def to_dict(self) -> dict[str, Any]: return {"kind": self.kind, "payload": _thaw_value(self.payload), "reason": self.reason, "target": self.target}
@runtime_checkable
class SupervisorJudge(Protocol):
    """可替换督导判断接口（REQ-11 / AC-16）：只读输入、只申请动作、不落账。"""
    def decide(self, context: JudgeContext) -> JudgeAction | None: ...
@dataclass(frozen=True, slots=True)
class PlannedEvent:
    """确定性代码侧根据已校验动作申请生成的单一合法账本事件载荷。"""
    event_type: str; actor_role: str; obj: dict[str, str]; payload: dict[str, Any]; at: str
    def to_dict(self) -> dict[str, Any]: return {"actor_role": self.actor_role, "at": self.at, "event_type": self.event_type, "object": dict(self.obj), "payload": _thaw_value(self.payload)}
@dataclass(frozen=True, slots=True)
class TickDecision:
    """单动作 tick 判定结果：每 tick 至多推进 1 个动作，空转（noop）零落账。"""
    tick: int; at: str; action: str; actions_advanced: int; reason: str
    target: str | None = None; judge_action: JudgeAction | None = None; planned_event: PlannedEvent | None = None
    selected_channel: str | None = None; dry_run: bool = False; ledger_writes: int = 0; retry_ready: bool = True
    next_retry_at: str | None = None; consumed_grant_seq: int | None = None
    def to_dict(self) -> dict[str, Any]: return {"action": self.action, "actions_advanced": self.actions_advanced, "at": self.at, "consumed_grant_seq": self.consumed_grant_seq, "dry_run": self.dry_run, "judge_action": None if self.judge_action is None else self.judge_action.to_dict(), "ledger_writes": self.ledger_writes, "next_retry_at": self.next_retry_at, "planned_event": None if self.planned_event is None else self.planned_event.to_dict(), "reason": self.reason, "retry_ready": self.retry_ready, "selected_channel": self.selected_channel, "target": self.target, "tick": self.tick}
@dataclass(frozen=True, slots=True)
class DryRunReport:
    """codist.supervisor dry-run --ticks <N> 确定性只读报告（ledger_writes 恒为 0）。"""
    ticks_requested: int; ticks_executed: int; actions_advanced: int; noop_ticks: int; ledger_writes: int; head_seq: int
    stage: str; active_drawing: str | None; current_task: str | None; at: str; decisions: tuple[TickDecision, ...]; input_hash: str; schema: str = DRY_RUN_SCHEMA
    def to_dict(self) -> dict[str, Any]: return {"actions_advanced": self.actions_advanced, "active_drawing": self.active_drawing, "at": self.at, "current_task": self.current_task, "decisions": [d.to_dict() for d in self.decisions], "head_seq": self.head_seq, "input_hash": self.input_hash, "ledger_writes": self.ledger_writes, "noop_ticks": self.noop_ticks, "ok": True, "schema": self.schema, "stage": self.stage, "ticks_executed": self.ticks_executed, "ticks_requested": self.ticks_requested}
@dataclass(frozen=True, slots=True)
class RoundReport:
    """离线整轮确定性循环运行报告。"""
    ticks_executed: int; actions_advanced: int; noop_ticks: int; committed_events: tuple[dict[str, Any], ...]
    decisions: tuple[TickDecision, ...]; selected_channels: tuple[str, ...]; input_hash: str
    def to_dict(self) -> dict[str, Any]: return {"actions_advanced": self.actions_advanced, "committed_count": len(self.committed_events), "decisions": [d.to_dict() for d in self.decisions], "input_hash": self.input_hash, "noop_ticks": self.noop_ticks, "selected_channels": list(self.selected_channels), "ticks_executed": self.ticks_executed}

def fold_retry_states(events: Sequence[Mapping[str, Any]], *, now: datetime) -> dict[str, RetryState]:
    """REQ-08 纯 fold：attempts 数本轮 ended、deferred 不计 attempts、ended 非 ok 与 deferred 合并按 15m/1h/3h 退避、ok 归零。"""
    moment, requested, raw = _check_aware(now), {}, {}
    for ev in _ordered_events(events, now=moment):
        etype, payload = ev.get("type"), ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}
        if etype == ledger_core.DISPATCH_REQUESTED and isinstance(did := payload.get("dispatch_id"), str) and did.strip(): requested[did] = payload; continue
        if etype in ("task.activated", "task.accepted"):
            key = _task_key_for_event(ev, requested)
            if etype == "task.accepted": raw[key] = [0, 0, None]
            elif key in raw: raw[key][0] = 0
            continue
        if etype not in (ledger_core.DISPATCH_ENDED, ledger_core.DISPATCH_DEFERRED): continue
        key, ev_at = _task_key_for_event(ev, requested), _parse_iso_aware(ev.get("at"))
        rec = raw.setdefault(key, [0, 0, None])
        if etype == ledger_core.DISPATCH_ENDED:
            if _is_ended_ok(payload): raw[key] = [0, 0, None]
            else:
                excerpt = payload.get("excerpt") if isinstance(payload.get("excerpt"), Mapping) else {}
                rec[0] += int(excerpt.get("reason") != "E_PROGRESS_STALE"); rec[1] += 1; rec[2] = ev_at
        else: rec[1] += 1; rec[2] = ev_at
    result: dict[str, RetryState] = {}
    for key in sorted(raw):
        attempts, failures, last_dt = raw[key]
        tier = min(failures, len(BACKOFF_SECONDS)) if failures > 0 else 0
        backoff_s = BACKOFF_SECONDS[tier - 1] if tier > 0 else 0
        next_dt = (last_dt + timedelta(seconds=backoff_s)) if (tier > 0 and last_dt is not None) else None
        ready = next_dt is None or moment >= next_dt
        wait_s = 0 if ready or next_dt is None else max(0, int(math.ceil((next_dt - moment).total_seconds())))
        result[key] = RetryState(key, attempts, failures, tier, backoff_s, None if last_dt is None else last_dt.isoformat(), None if next_dt is None else next_dt.isoformat(), ready, wait_s)
    return result

def validate_judge_instance(judge: object) -> None:
    """确认 Judge 仅暴露只读判断方法，严禁持有账本写句柄。"""
    if not callable(getattr(judge, "decide", None)): raise JudgeError(FIELD_RANGE, "/judge", "judge must implement callable decide(context)", "business_reject")
    for attr in sorted(FORBIDDEN_JUDGE_ATTRS):
        if getattr(judge, attr, None) is not None: raise JudgeError(FIELD_RANGE, f"/judge/{attr}", f"judge must not hold write handle or ledger attribute {attr!r}", "business_reject")
def validate_judge_action(action: object) -> JudgeAction | None:
    """校验 Judge 返回的动作申请：未登记动作或携带直接落账企图一律报 E_FIELD_OUT_OF_RANGE。"""
    if action is None: return None
    if not isinstance(action, JudgeAction): raise JudgeError(FIELD_RANGE, "/judge/action", f"judge must return JudgeAction or None, got {type(action).__name__}", "business_reject")
    if type(action.kind) is not str or action.kind not in _ACTION_SET: raise JudgeError(FIELD_RANGE, "/judge/action/kind", f"unregistered judge action kind {action.kind!r}", "business_reject")
    target, reason = _non_empty_line(action.target, "/judge/action/target"), _non_empty_line(action.reason, "/judge/action/reason")
    if not isinstance(action.payload, Mapping): raise JudgeError(FIELD_RANGE, "/judge/action/payload", "action payload must be a mapping", "business_reject")
    _scan_forbidden_keys(action.payload, "/judge/action/payload")
    payload = _thaw_value(action.payload)
    try: encoded = canonical_bytes(payload)
    except (TypeError, ValueError, UnicodeEncodeError) as exc: raise JudgeError(FIELD_RANGE, "/judge/action/payload", f"payload must be canonical JSON: {exc}", "business_reject") from exc
    if len(encoded) > ledger_core.MAX_PAYLOAD_BYTES: raise JudgeError(FIELD_RANGE, "/judge/action/payload", f"payload exceeds {ledger_core.MAX_PAYLOAD_BYTES} bytes", "business_reject")
    _validate_action_fields(action.kind, target, payload)
    return JudgeAction(kind=action.kind, target=target, reason=reason, payload=payload)
def _split_target(target: str) -> tuple[str | None, str | None]:
    match = _TARGET_RE.fullmatch(target)
    return (match.group(1), match.group(2)) if match is not None else (None, None)


def _task_block_version(payload: Mapping[str, Any]) -> str:
    version = payload.get("block_code_table", flow_model.BLOCK_CODE_TABLE_V1)
    if problems := ledger_shapes.block_code_table_violations({**payload, "block_code_table": version}):
        raise JudgeError(FIELD_RANGE, "/task.blocked", "; ".join(problems))
    return version


def _write_set_summary(task: Mapping[str, Any]) -> dict[str, Any]:
    declarations = task.get("declarations", {})
    scope = {key: declarations.get(key, []) for key in ("created", "modified", "retires", "writes")}
    paths = sorted({path for key in ("created", "modified", "retires") for item in scope[key]
                    if (path := item if isinstance(item, str) else item.get("path"))})
    return {"paths": paths, "sha256": content_hash({**scope, "touches": task.get("touches", [])})}


def _brief_block(drawing_id: str, revision: int, task_id: str, blocked_seq: int,
                 events: Sequence[dict[str, Any]]) -> Mapping[str, Any]:
    path = "/task.blocked"
    if type(blocked_seq) is not int or blocked_seq < 1:
        raise JudgeError(FIELD_RANGE, path, "expected a positive blocked event seq")
    if type(revision) is not int or revision < 1:
        raise JudgeError(FIELD_RANGE, path, "expected a positive candidate revision")
    try:
        ledger_core.verify_events(list(events))
    except ledger_core.LedgerError as exc:
        raise JudgeError(FIELD_RANGE, path, "blocked event requires a verified ledger chain") from exc
    context = deferred_resume.DrawingContext()
    for event in events:
        if event["seq"] > blocked_seq:
            break
        kind, payload, obj = event["type"], event["payload"], event["object"]
        if event["actor"]["role"] not in ledger_core.allowed_roles(kind):
            continue
        if event["seq"] < blocked_seq:
            context.record(event)
        elif kind == "task.blocked" and (payload.get("drawing_id"), payload.get("task_id")) == (drawing_id, task_id):
            scope = context.task_registration(obj, payload)
            if (scope is not None and scope.registration["revision"] == revision
                    and (scope.activation_seq is not None or obj.get("rev", obj.get("revision")) is not None)
                    and ("rev" not in obj or "revision" not in obj or obj["rev"] == obj["revision"])):
                _task_block_version(payload)
                return payload
    raise JudgeError(FIELD_RANGE, path, "blocked event does not match candidate drawing, task and revision")


def redispatch_brief(drawing_id: str, revision: int, task: Mapping[str, Any], *,
                     blocked_seq: int | None = None, events: Sequence[dict[str, Any]] = (),
                     suggested_action: str = "Verify live current authorization before explicit redispatch") -> dict[str, Any]:
    """Build a candidate row, optionally attributing a verified, version-matched block."""
    task_id = task["task_id"]
    blocked = _brief_block(drawing_id, revision, task_id, blocked_seq, events) if blocked_seq is not None else None
    return {"drawing_id": drawing_id, "task_id": task_id, "revision": revision,
            "write_set": _write_set_summary(task),
            "block_code": blocked["code"] if blocked is not None else None,
            "block_code_table": blocked.get("block_code_table") if blocked is not None else None,
            "reason": blocked.get("reason") if blocked is not None else None,
            "suggested_action": blocked["suggested_action"] if blocked is not None else suggested_action}


def redispatch_entry(raw: bytes, target: str | None) -> dict[str, Any] | None:
    """Validate the entire list before returning a matching row."""
    path = REDISPATCH_PATH
    try:
        rows = json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise JudgeError(FIELD_RANGE, path, f"invalid redispatch list: {exc}", "input_error") from exc
    if not isinstance(rows, list):
        raise JudgeError(FIELD_RANGE, path, "must contain an array of redispatch entries", "input_error")
    previous, matched = None, None
    for number, row in enumerate(rows, 1):
        if (not isinstance(row, dict) or type(row.get("drawing_id")) is not str
                or type(row.get("task_id")) is not str or not _TARGET_RE.fullmatch(f"{row['drawing_id']}/{row['task_id']}")
                or type(row.get("revision")) is not int or row["revision"] < 1):
            raise JudgeError(FIELD_RANGE, path, f"row {number} requires a valid drawing_id, task_id and revision", "input_error")
        key = (row["drawing_id"], row["task_id"])
        if previous is not None and key <= previous:
            raise JudgeError(FIELD_RANGE, path, "entries must be sorted and unique by (drawing_id, task_id)", "input_error")
        previous = key
        if target == "/".join(key):
            matched = row
    return matched


def select_redispatch_candidate(raw: bytes, pin: supervisor_queue.DrawingPin,
                               contract: dict[str, Any] | None, current: Mapping[str, Any] | None
                               ) -> tuple[str, dict[str, Any]] | None:
    """Bind the list to the verified active task, not the ordinary next route."""
    target = f"{pin.drawing_id}/{current['task_id']}" if current and contract else None
    candidate = redispatch_entry(raw, target)
    if candidate is None:
        return None
    if (contract["drawing_id"], contract["revision"], drawing_hash(contract)) != (pin.drawing_id, pin.revision, pin.drawing_hash):
        raise JudgeError(FIELD_RANGE, REDISPATCH_PATH, "current task contract does not match the active pin")
    return target, candidate


class AttemptPhase(StrEnum):
    RETIRED = "retired"
    PENDING = "pending"
    IN_FLIGHT = "in_flight"
    ENDED = "ended"


@dataclass(frozen=True)
class ResidentAttempt:
    request: dict[str, Any]
    pin: supervisor_queue.DrawingPin | None
    state: str
    refusal: str | None
    phase: AttemptPhase

    @property
    def can_consume(self) -> bool:
        return self.phase is AttemptPhase.IN_FLIGHT and self.refusal is None

    @property
    def can_settle(self) -> bool:
        return self.phase is AttemptPhase.ENDED and self.refusal is None


COMPLETED_REOPEN = "dispatch already completed this task activation"


def _drawing_pin(registration: Mapping[str, Any]) -> supervisor_queue.DrawingPin:
    return supervisor_queue.DrawingPin(registration["drawing_id"], registration["revision"], registration["drawing_hash"])


def resident_end_type(events: Sequence[dict[str, Any]], dispatch_id: str) -> Literal["completed", "killed"] | None:
    ended = None
    for event in reversed(events):
        data = event["payload"]
        if data.get("dispatch_id") != dispatch_id: continue
        if event["type"] == ledger_core.DISPATCH_ENDED and ended is None: ended = data["excerpt"]
        if event["type"] == ledger_core.DISPATCH_REQUESTED:
            if ended is None or (data["runner"]["channel"] == "dsh" and (not ended.get("envelope_sha256") or ended.get("terminal_state") == "channel_deferred")): return None
            return "killed" if ended.get("terminal_state") == "killed" else "completed"
    return None


def resident_attempts(events: Sequence[dict[str, Any]], folded: supervisor_reconcile.FoldState | None = None) -> tuple[dict[str, str], dict[str, ResidentAttempt]]:
    """Fold task lifecycles and bind only the latest worker request per target, regardless of actor."""
    context = deferred_resume.DrawingContext()
    active, states, activations, completions, boundaries, latest = None, {}, {}, {}, {}, {}
    requests, started, candidates = {}, set(), {}
    folded = folded or supervisor_reconcile.fold_dispatch_states(events)
    flying = {row.dispatch_id for row in folded.in_flight}
    for event in events:
        kind, data, seq = event["type"], event["payload"], event["seq"]
        if kind.startswith("drawing."):
            context.record(event)
            registration = context.active_registration()[1]
            active = _drawing_pin(registration) if registration else None
            if kind in ("drawing.closed", "drawing.reopened"): boundaries[data["drawing_id"]] = seq
        elif kind == ledger_core.DISPATCH_REQUESTED and data["kind"] == "worker" and event["actor"]["role"] in ledger_core.allowed_roles(kind):
            latest[data["target"]] = event, active
            requests[data["dispatch_id"]] = (active, data["target"]), seq
        elif kind == ledger_core.DISPATCH_STARTED and data["dispatch_id"] in requests and event["actor"]["role"] in ledger_core.allowed_roles(kind):
            started.add(data["dispatch_id"])
        elif (kind == ledger_core.DISPATCH_ENDED and data["outcome"] == "returned" and data["exit_code"] == 0
              and (did := data["dispatch_id"]) in started
              and event["actor"]["role"] in ledger_core.allowed_roles(kind) and data["excerpt"].get("terminal_state") in (None, "ready_to_accept")):
            key, requested_at = requests[did]
            if 0 < activations.get(key, 0) < requested_at:
                candidates.setdefault(key, set()).add(did)
        elif kind in plan_model.TASK_STATES:
            if kind in ("task.skipped", "task.resumed") and not deferred_resume.lifecycle_owner(event):
                continue
            if scope := context.task_registration(event["object"], data):
                pin = _drawing_pin(scope.registration)
                key = pin, f"{pin.drawing_id}/{data['task_id']}"
                state = data["to"] if kind == "task.unblocked" else plan_model.TASK_STATES[kind]
                if (states.get(key) == flow_model.ACCEPTED and kind != "task.activated") or (states.get(key) == flow_model.SKIPPED and kind == "task.blocked"): continue
                if kind == "task.unblocked" and (states.get(key) != flow_model.BLOCKED or state not in flow_model.next_states(flow_model.BLOCKED, kind)):
                    continue
                states[key] = "active" if state == flow_model.CURRENT else state
                if kind == "task.activated":
                    activations[key] = seq
                    completions.pop(key, None)
                    candidates.pop(key, None)
                elif kind == "task.completed":
                    eligible = candidates.pop(key, set())
                    owner = data["dispatch_id"] if "dispatch_id" in data else next(iter(eligible)) if len(eligible) == 1 else None
                    completions[key] = seq, owner
    attempts = {}
    for target, (request, pin) in sorted(latest.items(), key=lambda item: item[1][0]["seq"], reverse=True):
        key, seq = (pin, target), request["seq"]
        state, refusal = states.get(key, "pending"), None
        did = request["payload"]["dispatch_id"]
        completion, owner = completions.get(key, (0, None))
        phase = AttemptPhase.RETIRED
        if pin is None or not target.startswith(f"{pin.drawing_id}/") or pin != active:
            refusal = "dispatch drawing pin does not match the active drawing pin"
        elif boundaries.get(pin.drawing_id, 0) > seq:
            refusal = "drawing closed or reopened after dispatch"
        elif not request["payload"]["runner"].get("run_id"):
            refusal = "dispatch has no resident run id"
        elif not 0 < activations.get(key, 0) < seq:
            refusal = "dispatch is outside the current task activation"
        elif state in flow_model.TERMINAL_STATES | {flow_model.PENDING}:
            refusal = f"cannot settle task in {state}"
        else:
            phase = (AttemptPhase.IN_FLIGHT if did in flying else AttemptPhase.ENDED
                     if did in folded.ended_ids or did in folded.reconciled_ids else AttemptPhase.PENDING)
            if state == "active" and seq < completion: refusal = COMPLETED_REOPEN
            elif state not in ("active", flow_model.COMPLETED, flow_model.REVIEWING): refusal = f"cannot settle task in {state}"
            elif state != "active" and not seq < completion: refusal = "dispatch does not precede task completion in this activation"
            elif state != "active" and owner != did: refusal = "task completion is not attributable to this dispatch"
        attempts[target] = ResidentAttempt(request, pin, state, refusal, phase)
    return {target: state for (pin, target), state in states.items() if pin == active}, attempts


def ledger_drift(row, *, target, dispatch_id, history=()):
    kind, obj, data = row["type"], row["object"], row["payload"]
    if kind in ("note.recorded", "note.closed", "arch.registered") or kind.startswith("review."): return False
    if target is None: return True
    drawing_id, task_id = target.split("/")

    def proposal_target(event):
        body, subject = event["payload"], event["object"]
        if "drawing_id" in body or "task_id" in body: return body.get("drawing_id") in (None, drawing_id) and body.get("task_id") in (None, task_id, target)
        return subject.get("id") == target if subject.get("kind") == "task" else True

    def grant_target(body):
        grant_task = body["task"].strip() if isinstance(body.get("task"), str) else ""
        drawings = (body.get("scope") or {}).get("drawings")
        return not grant_task or grant_task == target or (grant_task == task_id and (not drawings or drawing_id in drawings))

    if kind.startswith("task."): return obj.get("id") == target or (data.get("drawing_id") == drawing_id and data.get("task_id") in (task_id, target))
    if kind.startswith("dispatch."): return (dispatch_id is not None and data.get("dispatch_id") == dispatch_id) or data.get("target") == target or obj.get("id") in (dispatch_id, target)
    if kind.startswith("proposal."):
        if kind == "proposal.raised": return proposal_target(row)
        raised = [ev for ev in history if ev["type"] == "proposal.raised" and ev["payload"].get("proposal_id") == data.get("proposal_id")]
        return not raised or any(proposal_target(ev) for ev in raised)
    if kind == "grant.issued": return grant_target(data)
    if kind == "grant.revoked":
        issued = [ev for ev in history if ev["type"] == "grant.issued" and ev["payload"].get("grant_id") == data.get("grant_id")]
        return not issued or any(grant_target(ev["payload"]) for ev in issued)
    return True


def open_dispatch_signal(events, after, target):
    drawing_id, task_id = target.split("/")
    closed = {row["payload"].get("note_seq") for row in events if row["type"] == "note.closed"}
    decided = {row["payload"].get("proposal_id") for row in events if row["type"] == "proposal.decided"}
    for row in events:
        if row["seq"] <= after:
            continue
        data = row["payload"]
        if row["type"] == "note.recorded" and row["seq"] not in closed and data["kind"] == "risk" and data["affects_current"] is True:
            return "risk_note"
        if row["type"] == "proposal.raised" and data["proposal_id"] not in decided and data.get("drawing_id") == drawing_id and data.get("task_id") in (task_id, target):
            return "propose_pending"
    return None


def judge_redispatch(candidate: Mapping[str, Any], facts: Mapping[str, Any],
                     events: Sequence[Mapping[str, Any]], *, now: datetime) -> None:
    """Reject candidates without current authority; replay facts without changing current or the ledger."""
    drawing_id, task_id, revision = (candidate.get(key) for key in ("drawing_id", "task_id", "revision"))
    target = f"{drawing_id}/{task_id}"
    path = "/redispatch/" + target
    context, closed, last_task_event = deferred_resume.DrawingContext(), False, None
    lifecycle = ("task.activated", "task.completed", "task.accepted", "task.blocked")
    for event in _ordered_events(events, now=now):
        context.record(event)
        kind, payload = event["type"], event["payload"]
        if kind in ("drawing.closed", "drawing.reopened") and payload.get("drawing_id") == drawing_id:
            closed = kind == "drawing.closed"
        if kind not in lifecycle or payload.get("task_id") != task_id:
            continue
        obj = event["object"]
        scope = context.task_registration(obj, payload)
        if kind == "task.accepted":
            owner = deferred_resume.lifecycle_owner(event)
            if owner == drawing_id or (owner == "" and scope is not None and scope.registration["drawing_id"] == drawing_id):
                last_task_event = kind
            continue
        if (scope is None or (scope.registration["drawing_id"], scope.registration["revision"]) != (drawing_id, revision)
                or (scope.activation_seq is None and obj.get("rev", obj.get("revision")) is None)):
            continue
        if last_task_event != "task.accepted":
            last_task_event = kind
    if closed:
        raise JudgeError(FIELD_RANGE, path, "drawing is closed")
    pin, _ = context.active_registration()
    if type(revision) is not int or pin is None or (pin["id"], pin["rev"]) != (drawing_id, revision):
        raise JudgeError(FIELD_RANGE, path, f"revision mismatch: candidate rev={revision!r}, active drawing pin={pin!r}")
    if last_task_event is not None and last_task_event != "task.activated":
        raise JudgeError(FIELD_RANGE, path, f"task already ended by {last_task_event}")
    task, contract = facts.get("current_task") or {}, facts.get("active_contract") or {}
    if facts.get("drawing_drift") and (facts.get("drawing") or {}).get("id") == drawing_id:
        raise JudgeError(FIELD_RANGE, path, "write-set drift: drawing no longer matches its registration")
    if (last_task_event is None or (contract.get("drawing_id"), task.get("task_id"), contract.get("revision"))
            != (drawing_id, task_id, revision)):
        raise JudgeError(FIELD_RANGE, path, "target must match the supervisor's current task with live task.activated authorization")
    if "write_set" in candidate and candidate["write_set"] != _write_set_summary(task):
        raise JudgeError(FIELD_RANGE, path, "write-set drift: redispatch summary differs from the registered task")


def _validate_action_fields(kind: str, target: str, payload: Mapping[str, Any]) -> None:
    if kind == "adjudicate_finding":
        _non_empty_line(payload.get("fid"), "/judge/action/payload/fid"); _non_empty_line(payload.get("verdict"), "/judge/action/payload/verdict")
        if "report_sha256" in payload and (type(payload["report_sha256"]) is not str or _SHA256_RE.fullmatch(payload["report_sha256"]) is None): raise JudgeError(FIELD_RANGE, "/judge/action/payload/report_sha256", "expected 64-hex sha256")
    elif kind == "insert_repair":
        _non_empty_line(payload.get("task_id", _split_target(target)[1]), "/judge/action/payload/task_id")
        if "findings" in payload and (not isinstance(payload["findings"], list) or any(type(x) is not str or not x.strip() for x in payload["findings"])): raise JudgeError(FIELD_RANGE, "/judge/action/payload/findings", "findings must be a list of non-empty strings")
    elif kind == "pause_stop":
        _non_empty_line(payload.get("task_id", _split_target(target)[1]), "/judge/action/payload/task_id")
        _task_block_version(payload)
        _non_empty_line(payload.get("suggested_action"), "/judge/action/payload/suggested_action"); _non_empty_line(payload.get("default_if_ignored"), "/judge/action/payload/default_if_ignored")
    elif kind == "select_channel":
        _non_empty_line(payload.get("channel"), "/judge/action/payload/channel")
    elif kind == "sign_drawing":
        if _DRAWING_ID_RE.fullmatch(target) is None: raise JudgeError(FIELD_RANGE, "/judge/action/target", f"invalid sign_drawing target {target!r}")
        drw = _non_empty_line(payload.get("drawing_id", target), "/judge/action/payload/drawing_id")
        if drw != target: raise JudgeError(FIELD_RANGE, "/judge/action/payload/drawing_id", f"payload.drawing_id {drw!r} must match action.target {target!r}")
        if type(payload.get("revision")) is not int or payload["revision"] < 1: raise JudgeError(FIELD_RANGE, "/judge/action/payload/revision", "revision must be a positive integer")
        cap = _non_empty_line(payload.get("capability_ref"), "/judge/action/payload/capability_ref")
        if _CAPABILITY_REF_RE.fullmatch(cap) is None or cap.rsplit(":", 1)[-1] != supervisor_queue.STAGE_CONFIRMATION: raise JudgeError(FIELD_RANGE, "/judge/action/payload/capability_ref", f"invalid operator {supervisor_queue.STAGE_CONFIRMATION!r} capability_ref")
    elif kind == "escalate":
        obj = payload.get("object")
        if not isinstance(obj, Mapping) or type(obj.get("kind")) is not str or obj["kind"] not in ledger_core.OBJECT_KINDS or type(obj.get("id")) is not str or not obj["id"].strip(): raise JudgeError(FIELD_RANGE, "/judge/action/payload/object", "escalate requires valid object{kind,id}")
        _non_empty_line(payload.get("detail"), "/judge/action/payload/detail"); _non_empty_line(payload.get("suggested_action"), "/judge/action/payload/suggested_action")

def plan_action_event(action: JudgeAction, *, now: datetime, events: Sequence[Mapping[str, Any]] = ()) -> PlannedEvent | None:
    """将单个已校验动作申请翻译为代码侧至多一条合法账本事件载荷（select_channel 与消费既有授权的 sign_drawing 不伪造新授权事件）。"""
    moment = _check_aware(now).astimezone(JUDGE_TZ)
    at_iso, p, (drw_t, tid_t) = moment.isoformat(), action.payload, _split_target(action.target)
    if action.kind == "select_channel": return None
    if action.kind == "sign_drawing":
        drw, rev, cap = str(p.get("drawing_id") or action.target), int(p["revision"]), str(p["capability_ref"])
        if _matching_drawing_grant(_ordered_events(events, now=moment), drw, rev, cap, moment) is None: raise JudgeError(FIELD_RANGE, "/judge/action/sign_drawing", "sign_drawing requires an existing active unrevoked operator grant.recorded in ledger", "business_reject")
        return None
    if action.kind == "adjudicate_finding":
        rid = str(p.get("review_id") or (action.target.removeprefix("review:") if action.target.startswith("review:") else action.target))
        body: dict[str, Any] = {"adjudicator": "supervisor", "fid": str(p["fid"]), "reason": action.reason, "review_id": rid, "verdict": str(p["verdict"])} | ({"report_sha256": str(p["report_sha256"])} if "report_sha256" in p else {})
        etype, role, obj = "finding.adjudicated", "reviewer", {"kind": "review", "id": rid}
    elif action.kind == "insert_repair":
        tid, drw = str(p.get("task_id") or tid_t), p.get("drawing_id", drw_t)
        body = {"reason": action.reason, "task_id": tid} | ({"drawing_id": drw.strip()} if isinstance(drw, str) and drw.strip() else {}) | ({"findings": list(p["findings"])} if "findings" in p else {}) | ({"capability_ref": cap.strip()} if isinstance(cap := p.get("capability_ref"), str) and cap.strip() else {})
        etype, role, obj = "task.repairing", "supervisor", {"kind": "task", "id": f"{body['drawing_id']}/{tid}" if "drawing_id" in body else tid}
    elif action.kind == "pause_stop":
        version = _task_block_version(p)
        tid, drw = str(p.get("task_id") or tid_t), p.get("drawing_id", drw_t)
        body = {"code": str(p["code"]), "default_if_ignored": str(p["default_if_ignored"]), "reason": action.reason, "suggested_action": str(p["suggested_action"]), "task_id": tid} | ({"drawing_id": drw.strip()} if isinstance(drw, str) and drw.strip() else {})
        if "block_code_table" in p: body["block_code_table"] = version
        etype, role, obj = "task.blocked", "supervisor", {"kind": "task", "id": f"{body['drawing_id']}/{tid}" if "drawing_id" in body else tid}
    else:
        body = {"detail": str(p["detail"]), "object": {"id": str(p["object"]["id"]), "kind": str(p["object"]["kind"])}, "reason": action.reason, "suggested_action": str(p["suggested_action"])} | ({"due_by": due.strip()} if isinstance(due := p.get("due_by"), str) and due.strip() else {})
        etype, role, obj = "escalation.raised", "supervisor", dict(body["object"])
    try: ledger_core.validate_payload(etype, body)
    except ledger_core.LedgerError as exc: raise JudgeError(FIELD_RANGE, f"/judge/action/{action.kind}", str(exc), "business_reject") from exc
    return PlannedEvent(event_type=etype, actor_role=role, obj=obj, payload=body, at=at_iso)
class FakeJudge:
    """离线确定性假 Judge 实现（AC-16）：无 LLM、无网络、无落账写句柄。"""
    def __init__(self, *, script: Sequence[JudgeAction | None] = (), policy: Callable[[JudgeContext], JudgeAction | None] | None = None) -> None:
        self._script, self._policy, self._cursor, self.contexts, self.decisions = tuple(script), policy, 0, [], []
    def decide(self, context: JudgeContext) -> JudgeAction | None:
        self.contexts.append(context)
        if self._cursor < len(self._script): action = self._script[self._cursor]; self._cursor += 1
        elif self._policy is not None: action = self._policy(context)
        else: action = self._default_policy(context)
        self.decisions.append(action); return action
    @staticmethod
    def _default_policy(context: JudgeContext) -> JudgeAction | None:
        if not context.signals or type(kind := context.signals[0].get("kind")) is not str or kind not in _ACTION_SET: return None
        sig = context.signals[0]
        return JudgeAction(kind=kind, target=str(sig.get("target") or context.current_task or context.active_drawing or "supervisor"), reason=str(sig.get("reason") or f"offline fake judge decision for {kind}"), payload=dict(sig.get("payload") or {}))
def _derive_context_state(ordered: Sequence[Mapping[str, Any]], facts: Mapping[str, Any] | None) -> tuple[str, str | None, int | None, str | None, str | None, str | None]:
    active_drw, active_rev, current_task, task_state = None, None, None, None
    for ev in ordered:
        etype, p, obj = ev.get("type"), ev.get("payload") if isinstance(ev.get("payload"), Mapping) else {}, ev.get("object") if isinstance(ev.get("object"), Mapping) else {}
        if etype == "drawing.activated" and isinstance(drw := p.get("drawing"), Mapping) and isinstance(drw.get("id"), str): active_drw, active_rev, current_task, task_state = drw["id"], (drw.get("rev") if type(drw.get("rev")) is int else None), None, None
        elif etype == "drawing.closed" and p.get("drawing_id") == active_drw: active_drw, active_rev, current_task, task_state = None, None, None, None
        elif etype in ("task.activated", "task.repairing", "task.blocked", "task.unblocked", "task.completed", "task.accepted", "task.skipped"):
            raw_id = obj.get("id") if isinstance(obj.get("id"), str) and "/" in obj["id"] else p.get("task_id")
            if isinstance(raw_id, str) and raw_id.strip():
                tid = f"{active_drw}/{raw_id}" if active_drw and "/" not in raw_id else raw_id
                if etype in ("task.accepted", "task.skipped"):
                    if current_task == tid: current_task, task_state = None, None
                elif etype == "task.unblocked":
                    if (dest := str(p.get("to") or "active")) == "pending":
                        if current_task == tid: current_task, task_state = None, None
                    else: current_task, task_state = tid, ("active" if dest == "current" else dest)
                else: current_task, task_state = tid, {"task.activated": "active", "task.repairing": "repairing", "task.blocked": "blocked", "task.completed": "completed"}[etype]
    ready_task, stage = None, "idle"
    if isinstance(facts, Mapping) and facts:
        stage = next_model.select_stage(facts)
        if active_drw is not None and current_task is None and stage == "dispatch":
            if isinstance(cand := next_model._ready_task(facts), Mapping) and isinstance(cand.get("task_id"), str): ready_task = f"{active_drw}/{cand['task_id']}"
    elif active_drw is not None: stage = "dispatch"
    return stage, active_drw, active_rev, current_task, task_state, ready_task

def _drawing_verified(facts: Mapping[str, Any] | None, active_drw: str | None, active_rev: int | None) -> bool:
    if active_drw is None: return True
    if not isinstance(facts, Mapping) or facts.get("drawing_drift"): return False
    f_drw = facts.get("drawing")
    return isinstance(f_drw, Mapping) and f_drw.get("id") == active_drw and (active_rev is None or f_drw.get("revision") == active_rev)
class DeterministicTickLoop:
    """确定性单动作 tick 调度器：判断归 Judge 申请动作、校验与落账归代码，每 tick 至多推进 1 个动作。"""
    def step(
        self, events: Sequence[Mapping[str, Any]], *, now: datetime, tick: int = 1, judge: SupervisorJudge | None = None,
        facts: Mapping[str, Any] | None = None, pending_drawings: Sequence[str] = (), signals: Sequence[Mapping[str, Any]] = (),
        available_channels: Sequence[str] = (), candidate_drawing: Mapping[str, Any] | None = None,
        commit_event: Callable[[PlannedEvent], dict[str, Any]] | None = None, dry_run: bool = False,
    ) -> TickDecision:
        moment = _check_aware(now).astimezone(JUDGE_TZ); at_iso = moment.isoformat()
        ordered = _ordered_events(events, now=moment); head_seq = int(ordered[-1]["seq"]) if ordered else 0
        retry_map = fold_retry_states(ordered, now=moment)
        in_flight = tuple(item.dispatch_id for item in supervisor_reconcile.fold_dispatch_states(ordered).in_flight)
        stage, active_drw, active_rev, current_task, task_state, ready_task = _derive_context_state(ordered, facts)
        retry = retry_map.get(current_task) if current_task is not None else None
        pending = tuple(str(d).strip() for d in pending_drawings if str(d).strip())
        if judge is not None:
            validate_judge_instance(judge)
            ctx = JudgeContext(tick, at_iso, stage, active_drw, current_task, task_state, head_seq, in_flight, retry, pending, tuple(_freeze_value(s) for s in signals), tuple(available_channels), None if candidate_drawing is None else _freeze_value(candidate_drawing))
            action = validate_judge_action(judge.decide(ctx))
            if action is None: return TickDecision(tick, at_iso, "noop", 0, "judge_idle", current_task or active_drw, dry_run=dry_run, retry_ready=True if retry is None else retry.retry_ready, next_retry_at=None if retry is None else retry.next_retry_at)
            grant_seq = None
            if action.kind == "sign_drawing":
                p = action.payload; matched = _matching_drawing_grant(ordered, str(p.get("drawing_id") or action.target), int(p["revision"]), str(p["capability_ref"]), moment)
                if matched is None: raise JudgeError(FIELD_RANGE, "/judge/action/sign_drawing", "sign_drawing requires an existing active unrevoked operator grant.recorded in ledger", "business_reject")
                grant_seq = int(matched["seq"])
            planned, writes = plan_action_event(action, now=moment, events=ordered), 0
            if not dry_run and planned is not None and commit_event is not None: commit_event(planned); writes = 1
            return TickDecision(tick, at_iso, action.kind, 1, action.reason, action.target, action, planned, str(action.payload["channel"]) if action.kind == "select_channel" else None, dry_run, writes, True if retry is None else retry.retry_ready, None if retry is None else retry.next_retry_at, grant_seq)
        if in_flight: return TickDecision(tick, at_iso, "noop", 0, "in_flight", current_task or active_drw, dry_run=dry_run)
        if retry is not None and not retry.retry_ready: return TickDecision(tick, at_iso, "noop", 0, "backoff_wait", current_task, dry_run=dry_run, retry_ready=False, next_retry_at=retry.next_retry_at)
        if task_state == "blocked": return TickDecision(tick, at_iso, "noop", 0, "task_blocked", current_task, dry_run=dry_run)
        if active_drw is not None and not _drawing_verified(facts, active_drw, active_rev): return TickDecision(tick, at_iso, "noop", 0, "drawing_unverified_or_drift", current_task or active_drw, dry_run=dry_run)
        if stage == "close" and active_drw is not None: return TickDecision(tick, at_iso, "close_milestone", 1, "all_tasks_done", (str(facts.get("milestone") or "") if isinstance(facts, Mapping) else "") or active_drw, dry_run=dry_run)
        if current_task is not None and task_state in ("active", "current"): return TickDecision(tick, at_iso, "dispatch", 1, "ready_current_task", current_task, dry_run=dry_run)
        if ready_task is not None: return TickDecision(tick, at_iso, "activate_task", 1, "ready_pending_task", ready_task, dry_run=dry_run)
        if active_drw is None and pending: return TickDecision(tick, at_iso, "activate_drawing", 1, "pending_drawing_queued", pending[0], dry_run=dry_run)
        return TickDecision(tick, at_iso, "noop", 0, "idle", current_task or active_drw, dry_run=dry_run)
    def run_round(
        self, events: Sequence[Mapping[str, Any]], *, start_now: datetime, judge: SupervisorJudge,
        commit_event: Callable[[PlannedEvent], dict[str, Any]] | None = None, max_ticks: int = 1,
        tick_interval_s: int = MIN_TICK_INTERVAL_S, facts: Mapping[str, Any] | None = None,
        pending_drawings: Sequence[str] = (), signals_by_tick: Mapping[int, Sequence[Mapping[str, Any]]] | None = None,
        available_channels: Sequence[str] = (), events_provider: Callable[[], Sequence[Mapping[str, Any]]] | None = None,
    ) -> RoundReport:
        base = _check_aware(start_now).astimezone(JUDGE_TZ)
        if type(max_ticks) is not int or not (1 <= max_ticks <= MAX_ROUND_TICKS): raise JudgeError(FIELD_RANGE, "/max_ticks", f"max_ticks must be between 1 and {MAX_ROUND_TICKS}", "input_error")
        if type(tick_interval_s) is not int or tick_interval_s < MIN_TICK_INTERVAL_S: raise JudgeError(FIELD_RANGE, "/tick_interval_s", f"tick_interval_s must be >= {MIN_TICK_INTERVAL_S}", "input_error")
        validate_judge_instance(judge)
        decisions, committed, channels, tick_inputs = [], [], [], []
        def _commit_and_track(planned: PlannedEvent) -> dict[str, Any]:
            ev = commit_event(planned) if commit_event is not None else {"at": planned.at, "object": planned.obj, "payload": planned.payload, "type": planned.event_type}
            committed.append(ev); return ev
        for idx in range(1, max_ticks + 1):
            at = base + timedelta(seconds=(idx - 1) * tick_interval_s)
            cur_events = events_provider() if events_provider is not None else events
            cur_sigs = () if signals_by_tick is None else signals_by_tick.get(idx, ())
            tick_inputs.append({"at": at.isoformat(), "events_hash": _events_digest(_ordered_events(cur_events, now=at)), "signals": _thaw_value(list(cur_sigs)), "tick": idx})
            dec = self.step(cur_events, now=at, tick=idx, judge=judge, facts=facts, pending_drawings=pending_drawings, signals=cur_sigs, available_channels=available_channels, commit_event=_commit_and_track, dry_run=False)
            decisions.append(dec)
            if dec.selected_channel is not None: channels.append(dec.selected_channel)
        in_hash = sha256_hex(canonical_bytes({"available_channels": list(available_channels), "facts": _thaw_value(facts or {}), "max_ticks": max_ticks, "pending": list(pending_drawings), "start_now": base.isoformat(), "tick_inputs": tick_inputs, "tick_interval_s": tick_interval_s}))
        return RoundReport(len(decisions), sum(d.actions_advanced for d in decisions), sum(1 for d in decisions if d.action == "noop"), tuple(committed), tuple(decisions), tuple(channels), in_hash)

def plan_dry_run_ticks(
    events: Sequence[Mapping[str, Any]], *, ticks: int, now: datetime, facts: Mapping[str, Any] | None = None,
    pending_drawings: Sequence[str] = (), tick_interval_s: int = MIN_TICK_INTERVAL_S,
) -> DryRunReport:
    """只读单动作 dry-run 规划（AC-13）：恒零落账、每 tick 至多推进 1 个动作、空转输出 noop，ticks 有界防耗尽。"""
    if type(ticks) is not int or not (1 <= ticks <= MAX_DRY_RUN_TICKS): raise JudgeError(FIELD_RANGE, "/ticks", f"ticks must be between 1 and {MAX_DRY_RUN_TICKS}", "input_error")
    if type(tick_interval_s) is not int or tick_interval_s < MIN_TICK_INTERVAL_S: raise JudgeError(FIELD_RANGE, "/tick_interval_s", f"tick_interval_s must be >= {MIN_TICK_INTERVAL_S}", "input_error")
    base = _check_aware(now).astimezone(JUDGE_TZ)
    ordered = _ordered_events(events, now=base); head_seq = int(ordered[-1]["seq"]) if ordered else 0
    stage, active_drw, _, current_task, task_state, _ = _derive_context_state(ordered, facts)
    sim_events, sim_pending, sim_facts = list(ordered), [str(d).strip() for d in pending_drawings if str(d).strip()], (dict(facts) if isinstance(facts, Mapping) else {})
    loop, decisions, next_seq = DeterministicTickLoop(), [], head_seq + 1
    for idx in range(1, ticks + 1):
        at = base + timedelta(seconds=(idx - 1) * tick_interval_s)
        dec = loop.step(sim_events, now=at, tick=idx, judge=None, facts=sim_facts, pending_drawings=sim_pending, dry_run=True)
        decisions.append(dec)
        if dec.action == "dispatch" and dec.target is not None:
            did = f"D-dryrun-{idx}"
            sim_events.append({"seq": next_seq, "type": ledger_core.DISPATCH_REQUESTED, "at": at.isoformat(), "actor": {"id": "codist.supervisor", "role": "supervisor"}, "object": {"kind": "dispatch", "id": did}, "payload": {"dispatch_id": did, "target": dec.target, "runner": {"run_id": f"r-{idx}"}}})
            sim_events.append({"seq": next_seq + 1, "type": ledger_core.DISPATCH_STARTED, "at": at.isoformat(), "actor": {"id": "codist.supervisor", "role": "supervisor"}, "object": {"kind": "dispatch", "id": did}, "payload": {"dispatch_id": did, "prompt_sha256": "0" * 64}}); next_seq += 2
        elif dec.action == "activate_task" and dec.target is not None:
            drw, tid = _split_target(dec.target)
            sim_events.append({"seq": next_seq, "type": "task.activated", "at": at.isoformat(), "actor": {"id": "codist.supervisor", "role": "supervisor"}, "object": {"kind": "task", "id": dec.target}, "payload": {"drawing_id": drw or "", "task_id": tid or dec.target}}); next_seq += 1
        elif dec.action == "activate_drawing" and sim_pending:
            drw_id = sim_pending.pop(0)
            sim_events.append({"seq": next_seq, "type": "drawing.activated", "at": at.isoformat(), "actor": {"id": "codist.supervisor", "role": "supervisor"}, "object": {"kind": "drawing", "id": drw_id}, "payload": {"drawing": {"id": drw_id, "rev": 1}}}); next_seq += 1
        elif dec.action == "close_milestone": sim_facts = {**sim_facts, "milestone_closed": True}
    in_hash = sha256_hex(canonical_bytes({"active_drawing": active_drw, "at": base.isoformat(), "current_task": current_task, "events_hash": _events_digest(ordered), "facts": _thaw_value(facts or {}), "head_seq": head_seq, "pending": list(pending_drawings), "stage": stage, "task_state": task_state, "tick_interval_s": tick_interval_s, "ticks": ticks}))
    return DryRunReport(ticks, len(decisions), sum(d.actions_advanced for d in decisions), sum(1 for d in decisions if d.action == "noop"), 0, head_seq, stage, active_drw, current_task, base.isoformat(), tuple(decisions), in_hash)
def render_dry_run_text(report: DryRunReport) -> str:
    """渲染 codist.supervisor dry-run 的简洁确定性文本摘要。"""
    actions = ",".join(d.action for d in report.decisions) or "noop"
    return f"ok: dry-run ticks={report.ticks_executed} actions_advanced={report.actions_advanced} noop_ticks={report.noop_ticks} ledger_writes={report.ledger_writes} actions=[{actions}]"
