"""未收敛轮键 dispatch_id 阶梯、amend 动作闭集、改图预算与 BLOCK_* 防绕过守卫（domain 层，≤400 行，零 IO/零墙钟）。"""
from __future__ import annotations
import re
from collections.abc import Callable, Mapping, Sequence; from dataclasses import dataclass; from datetime import datetime, timedelta; from types import MappingProxyType; from typing import Any, Literal; from zoneinfo import ZoneInfo
from . import codes, deferred_resume, drawing_codes, flow_model, ledger_core, ledger_shapes, supervisor_authority, supervisor_judge, supervisor_queue, supervisor_reconcile, supervisor_resume, ledger_time_view
from .canonical import canonical_bytes, sha256_hex
SCHEMA, GATE_SCHEMA, WAKE_SCHEMA, CONVERGE_TZ = "codist/supervisor-converge@1", "codist/supervisor-converge-gate@1", "codist/supervisor-wake@1", ZoneInfo("Asia/Shanghai")
WAKE_INVALID, FIELD_RANGE, QUEUE_INVALID, DEPENDS_CYCLE, AMEND_OUT_OF_SCOPE = "E_SUPERVISOR_WAKE_INVALID", "E_FIELD_OUT_OF_RANGE", supervisor_queue.INVALID, supervisor_queue.CYCLE, supervisor_authority.AMEND_OUT_OF_SCOPE
BLOCK_AMEND_BUDGET, BLOCK_CONFIRM_REQUIRED, BLOCK_VERDICT_CONFLICT = "BLOCK_AMEND_BUDGET", "BLOCK_CONFIRM_REQUIRED", "BLOCK_VERDICT_CONFLICT"
DEFAULT_CONVERGENCE_K, DEFAULT_AMEND_BUDGET, MAX_DRAWING_TASKS, _MAX_REASON_CHARS = 2, supervisor_authority.DEFAULT_AMEND_BUDGET, 60, 512
REQ39_BUDGET_DEFAULTS = MappingProxyType({"amend_budget": DEFAULT_AMEND_BUDGET, "max_drawing_tasks": MAX_DRAWING_TASKS, "repair_rounds_k": DEFAULT_CONVERGENCE_K})
NON_CONVERGENT_TERMINALS, INTERMEDIATE_TERMINALS = frozenset({"max_rounds_reached", "failed", "timed_out"}), frozenset({"ready_to_accept"})
_CLEARED_STATUSES, _BLOCKING_SEVS, _GROUP_KEYS = frozenset({"resolved", "fixed", "closed", "waived", "false_positive"}), frozenset({"p0", "p1"}), ("channel", "vendor", "model", "effort", "group_id")
_TASK_STATES = {"task.activated": flow_model.CURRENT, "task.completed": flow_model.COMPLETED, "task.accepted": flow_model.ACCEPTED, "task.repairing": flow_model.REPAIRING, "task.blocked": flow_model.BLOCKED, "task.skipped": flow_model.SKIPPED, "task.resumed": flow_model.PENDING}
_ACTION_ROWS: tuple[tuple[str, str, str, bool, bool], ...] = (("amend_repair", "repair", "codist.drawing amend --reason repair", True, False), ("repair_drawing", "repair", "codist.supervisor queue add <DRW> --repair", True, False), ("amend_drawing", "amend", "codist.drawing amend", True, False), ("adjust_milestone", "plan", "codist.milestones", False, False), ("adjust_arch", "arch", "codist.arch", False, False), ("record_debt", "debt", "codist.supervisor debt add", False, False), ("defer_task", "debt", "task.skipped(kind='deferred', resume_after=...)", False, False), ("switch_group", "channel", "codist.supervisor dispatch --group", True, False), ("escalate_human", "escalate", "task.blocked", False, True))
AMEND_ACTIONS: tuple[str, ...] = tuple(row[0] for row in _ACTION_ROWS); _AMEND_ACTION_SET, RESET_INTERVENTION_ACTIONS = frozenset(AMEND_ACTIONS), frozenset(row[0] for row in _ACTION_ROWS if row[3])
AMEND_ACTION_SPECS: Mapping[str, Mapping[str, Any]] = MappingProxyType({n: MappingProxyType({"category": c, "cli": cli, "requires_human": h, "resets_counter": r}) for n, c, cli, r, h in _ACTION_ROWS})
_TARGET_RE, _DRAWING_RE, _TASK_RE = re.compile(r"^(DRW-[0-9]+)/(T[0-9]+)\Z"), re.compile(r"^DRW-[0-9]+\Z"), re.compile(r"^T[0-9]+\Z")
Category = Literal["business_reject", "input_error", "conflict"]
class ConvergenceError(ValueError):
    def __init__(self, code: str, path: str, detail: str, kind: Category = "input_error", *, wake_packet: dict[str, Any] | None = None) -> None: self.code, self.path, self.detail, self.kind, self.wake_packet = code, path, detail, kind, wake_packet; self.fix = codes.OTHER_CODES[code]["fix"] if code in codes.OTHER_CODES else (codes.CODES[code].fix if code in codes.CODES else (drawing_codes.DRAWING_CODES[code].fix if code in drawing_codes.DRAWING_CODES else "")); super().__init__(f"{code}: {path}: {detail}")
    def to_dict(self) -> dict[str, Any]: return {"code": self.code, "fix": self.fix, "kind": self.kind, "message": self.detail, "ok": False, "path": self.path} | ({"wake_packet": dict(self.wake_packet)} if self.wake_packet is not None else {})
@dataclass(frozen=True, slots=True)
class RoundRecord:
    dispatch_id: str; task_key: str; epoch: int; run_ids: tuple[str, ...]; review_ids: tuple[str, ...]; signals: tuple[str, ...]; non_convergent: bool; intermediate_converged: bool; group_signature: str | None; first_seq: int; last_at: str | None
    def to_dict(self) -> dict[str, Any]: return {"dispatch_id": self.dispatch_id, "epoch": self.epoch, "first_seq": self.first_seq, "group_signature": self.group_signature, "intermediate_converged": self.intermediate_converged, "last_at": self.last_at, "non_convergent": self.non_convergent, "review_ids": list(self.review_ids), "run_ids": list(self.run_ids), "signals": list(self.signals), "task_key": self.task_key}
@dataclass(frozen=True, slots=True)
class TaskConvergence:
    task_key: str; drawing_id: str | None; task_id: str | None; threshold_k: int; non_convergent_count: int; failed_round_keys: tuple[str, ...]; intermediate_convergences: int; intervention_count: int; last_reset_kind: str | None; last_reset_seq: int | None; tripped: bool; resend_blocked: bool; last_group_signature: str | None; rounds: tuple[RoundRecord, ...]; wake_packet: dict[str, Any] | None = None
    def to_dict(self) -> dict[str, Any]: return {"drawing_id": self.drawing_id, "failed_round_keys": list(self.failed_round_keys), "intermediate_convergences": self.intermediate_convergences, "intervention_count": self.intervention_count, "last_group_signature": self.last_group_signature, "last_reset_kind": self.last_reset_kind, "last_reset_seq": self.last_reset_seq, "non_convergent_count": self.non_convergent_count, "resend_blocked": self.resend_blocked, "rounds": [r.to_dict() for r in self.rounds], "task_id": self.task_id, "task_key": self.task_key, "threshold_k": self.threshold_k, "tripped": self.tripped, "wake_packet": None if self.wake_packet is None else dict(self.wake_packet)}
@dataclass(frozen=True, slots=True)
class LadderSnapshot:
    at: str; head_seq: int; default_k: int; run_to_dispatch: Mapping[str, str]; tasks: Mapping[str, TaskConvergence]; input_hash: str; schema: str = SCHEMA
    def to_dict(self) -> dict[str, Any]: return {"at": self.at, "default_k": self.default_k, "head_seq": self.head_seq, "input_hash": self.input_hash, "run_to_dispatch": dict(self.run_to_dispatch), "schema": self.schema, "tasks": {k: v.to_dict() for k, v in self.tasks.items()}}
@dataclass(frozen=True, slots=True)
class ResendDecision:
    allowed: bool; task_key: str; non_convergent_count: int; threshold_k: int; error_code: str | None = None; error_kind: Category | None = None; reason: str = ""; wake_packet: dict[str, Any] | None = None; allowed_actions: tuple[str, ...] = ()
    def to_dict(self) -> dict[str, Any]: return {"allowed": self.allowed, "allowed_actions": list(self.allowed_actions), "error_code": self.error_code, "error_kind": self.error_kind, "non_convergent_count": self.non_convergent_count, "reason": self.reason, "task_key": self.task_key, "threshold_k": self.threshold_k, "wake_packet": None if self.wake_packet is None else dict(self.wake_packet)}
@dataclass(frozen=True, slots=True)
class AmendPlan:
    action: str; target: str; resets_counter: bool; cli_hint: str; reason: str; planned_events: tuple[supervisor_judge.PlannedEvent, ...]; metadata: dict[str, Any]; at: str
    def to_dict(self) -> dict[str, Any]: return {"action": self.action, "at": self.at, "cli_hint": self.cli_hint, "metadata": _thaw(self.metadata), "planned_events": [ev.to_dict() for ev in self.planned_events], "reason": self.reason, "resets_counter": self.resets_counter, "target": self.target}
@dataclass(frozen=True, slots=True)
class DeferredWindowStatus:
    at: str; stage: str; resume_hints: tuple[dict[str, Any], ...]; debt_clearance_prompt: bool; debt_items: tuple[dict[str, Any], ...]; reason: str
    def to_dict(self) -> dict[str, Any]: return {"at": self.at, "debt_clearance_prompt": self.debt_clearance_prompt, "debt_items": [_thaw(item) for item in self.debt_items], "reason": self.reason, "resume_hints": [_thaw(item) for item in self.resume_hints], "stage": self.stage}
@dataclass(frozen=True, slots=True)
class AmendBudgetState:
    drawing_id: str; used_amends: int; effective_budget: int; exhausted: bool; frozen_tasks: tuple[str, ...]
    def to_dict(self) -> dict[str, Any]: return {"drawing_id": self.drawing_id, "effective_budget": self.effective_budget, "exhausted": self.exhausted, "frozen_tasks": list(self.frozen_tasks), "used_amends": self.used_amends}
@dataclass(frozen=True, slots=True)
class BlockRecord:
    task_key: str; blocked_code: str; blocked_seq: int; reason: str; blocked_round_keys: tuple[str, ...]
    def to_dict(self) -> dict[str, Any]: return {"blocked_code": self.blocked_code, "blocked_round_keys": list(self.blocked_round_keys), "blocked_seq": self.blocked_seq, "reason": self.reason, "task_key": self.task_key}
@dataclass(frozen=True, slots=True)
class GateDecision:
    allowed: bool; stop_required: bool; target: str; reason: str; at: str; input_hash: str; error_code: str | None = None; error_kind: Category | None = None; blocked_code: str | None = None; auto_blocked: bool = False; used_amends: int = 0; amend_budget: int = DEFAULT_AMEND_BUDGET; non_convergent_count: int = 0; threshold_k: int = DEFAULT_CONVERGENCE_K; intervention_count: int = 0; blocked_round_keys: tuple[str, ...] = (); planned_events: tuple[supervisor_judge.PlannedEvent, ...] = (); wake_packet: dict[str, Any] | None = None; ops_level: str = "info"; ops_event: str = "supervisor.convergence.checked"; schema: str = GATE_SCHEMA
    def to_dict(self) -> dict[str, Any]: return {"allowed": self.allowed, "amend_budget": self.amend_budget, "at": self.at, "auto_blocked": self.auto_blocked, "blocked_code": self.blocked_code, "blocked_round_keys": list(self.blocked_round_keys), "error_code": self.error_code, "error_kind": self.error_kind, "input_hash": self.input_hash, "intervention_count": self.intervention_count, "non_convergent_count": self.non_convergent_count, "ops_event": self.ops_event, "ops_level": self.ops_level, "planned_events": [ev.to_dict() for ev in self.planned_events], "reason": self.reason, "schema": self.schema, "stop_required": self.stop_required, "target": self.target, "threshold_k": self.threshold_k, "used_amends": self.used_amends, "wake_packet": None if self.wake_packet is None else dict(self.wake_packet)}
    def ops_payload(self, committed_seqs: Sequence[int] = ()) -> dict[str, Any]: return {"allowed": self.allowed, "amend_budget": self.amend_budget, "auto_blocked": self.auto_blocked, "blocked_code": self.blocked_code, "blocked_round_keys": list(self.blocked_round_keys), "committed_seqs": [int(s) for s in committed_seqs], "error_code": self.error_code, "input_hash": self.input_hash, "intervention_count": self.intervention_count, "non_convergent_count": self.non_convergent_count, "reason": self.reason, "stop_required": self.stop_required, "target": self.target, "threshold_k": self.threshold_k, "used_amends": self.used_amends}
    def cli_result(self, committed: Sequence[dict[str, Any]], ops_entry: dict[str, Any] | None = None, *, wake_path: str | None = None) -> dict[str, Any]: return {"allowed": self.allowed, "auto_blocked": self.auto_blocked, "blocked_code": self.blocked_code, "committed_events": list(committed), "decision": self.to_dict(), "error_code": self.error_code, "input_hash": self.input_hash, "ok": self.allowed, "ops_entry": ops_entry, "stop_required": self.stop_required, "wake_path": wake_path}
def _check_aware(value: object, path: str = "/now") -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None: raise ConvergenceError(FIELD_RANGE, path, "injected timezone-aware clock is required", "input_error")
    return value.astimezone(CONVERGE_TZ)
def _parse_iso_aware(raw: object) -> datetime | None:
    if not isinstance(raw, str) or not raw.strip(): return None
    try: p = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw); return p if p.tzinfo is not None and p.utcoffset() is not None else None
    except ValueError: return None
def _line(value: object, path: str) -> str:
    if type(value) is not str or not value.strip() or any(ch in value for ch in ("\r", "\n", "\0")): raise ConvergenceError(FIELD_RANGE, path, "expected a non-empty single-line string", "input_error")
    return clean if len(clean := value.strip()) <= _MAX_REASON_CHARS else clean[: _MAX_REASON_CHARS - 3] + "..."
def _s(mapping: Mapping[str, Any], key: str) -> str | None: return val.strip() if type(val := mapping.get(key)) is str and val.strip() else None
def _thaw(value: Any) -> Any: return {str(k): _thaw(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))} if isinstance(value, Mapping) else ([_thaw(i) for i in value] if isinstance(value, (list, tuple)) else value)
def _split_task_key(task_key: str) -> tuple[str | None, str | None]: return (m.group(1), m.group(2)) if (m := _TARGET_RE.fullmatch(task_key)) else ((None, task_key) if _TASK_RE.fullmatch(task_key) else (None, None))
def _new_tstate() -> dict[str, Any]: return {"epoch": 0, "failed": [], "interm": 0, "interventions": 0, "last_reset_kind": None, "last_reset_seq": None, "last_group": None, "rounds": [], "evidence": []}
def _planned(event_type: str, actor_role: str, obj: dict[str, Any], payload: dict[str, Any], *, at: str) -> supervisor_judge.PlannedEvent:
    if event_type not in ledger_core.EVENT_TYPES or actor_role not in ledger_core.allowed_roles(event_type): raise ConvergenceError(FIELD_RANGE, f"/event/{event_type}", "event violates ledger capability table", "input_error")
    try: ledger_core.validate_payload(event_type, payload)
    except ledger_core.LedgerError as exc: raise ConvergenceError(FIELD_RANGE, f"/event/{event_type}/payload", str(exc), "input_error") from exc
    if len(canonical_bytes(payload)) > ledger_core.MAX_PAYLOAD_BYTES: raise ConvergenceError(FIELD_RANGE, f"/event/{event_type}/payload", "payload exceeds MAX_PAYLOAD_BYTES", "input_error")
    return supervisor_judge.PlannedEvent(event_type=event_type, actor_role=actor_role, obj=dict(obj), payload=dict(payload), at=at)
def _blocked_task_event(drw: str, tid: str, code: str, reason: str, suggested: str, default_ignored: str, *, at: str) -> supervisor_judge.PlannedEvent:
    if code not in flow_model.TASK_BLOCKED_CODES: raise ConvergenceError(FIELD_RANGE, "/task_blocked/code", f"invalid task blocked code {code!r}", "input_error")
    return _planned("task.blocked", "supervisor", {"kind": "task", "id": f"{drw}/{tid}"}, {"code": code, "default_if_ignored": _line(default_ignored, "/default_if_ignored"), "drawing_id": drw, "reason": _line(reason, "/reason"), "suggested_action": _line(suggested, "/suggested_action"), "task_id": tid}, at=at)
def _partition_events(events: Sequence[Mapping[str, Any]], *, now: datetime) -> tuple[list[Mapping[str, Any]], set[str]]:
    if isinstance(events, (str, bytes, bytearray, Mapping)) or not isinstance(events, Sequence): raise ConvergenceError("E_TYPE_MISMATCH", "/events", "events must be a sequence of mappings", "input_error")
    ordered = sorted((ev for ev in events if isinstance(ev, Mapping) and type(ev.get("seq")) is int and ev["seq"] >= 1),
                     key=lambda ev: ev["seq"])
    prefix = ledger_time_view.visible_prefix(ordered, now)
    def relevant(ev):
        return ledger_core.event_role_allowed(ev) and isinstance(ev.get("payload"), Mapping) and isinstance(ev.get("object"), Mapping)
    future_runs = {rid for ev in ordered[len(prefix):] if relevant(ev) and ev.get("type") in (ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED)
                   and isinstance(runner := ev["payload"].get("runner"), Mapping) and (rid := _s(runner, "run_id"))}
    return [ev for ev in prefix if relevant(ev)], future_runs
def _group_parts(runner: Mapping[str, Any] | None, *, fallback_group_id: str | None = None) -> dict[str, str]:
    src, fb = (runner if isinstance(runner, Mapping) else {}), (fallback_group_id.strip() if isinstance(fallback_group_id, str) and fallback_group_id.strip() else None)
    return {k: v for k, v in (("channel", _s(src, "channel")), ("vendor", _s(src, "vendor") or _s(src, "provider")), ("model", _s(src, "model")), ("effort", _s(src, "effort")), ("group_id", _s(src, "group_id") or _s(src, "group") or fb)) if v is not None}
def _format_group_sig(parts: Mapping[str, str]) -> str | None: return "|".join(f"{k}={parts[k]}" for k in _GROUP_KEYS if k in parts) if parts else None
def _parse_group_sig(sig: str | None) -> dict[str, str]: return {(("vendor" if k == "provider" else k) if sep else "group_id"): (v.strip() if sep else seg.strip()) for seg in sig.strip().split("|") for k, sep, v in (seg.partition("="),) if (sep and ("vendor" if k == "provider" else k) in _GROUP_KEYS and v.strip()) or (not sep and seg.strip())} if isinstance(sig, str) and sig.strip() else {}
def _is_group_changed(old_sig: str | None, new_sig: str | None) -> bool: old_p, new_p = _parse_group_sig(old_sig), _parse_group_sig(new_sig); return bool(old_p and new_p) and (any(old_p.get(k) != v for k, v in new_p.items() if k in old_p) or (bool(new_p.get("group_id")) and new_p.get("group_id") != old_p.get("group_id")))
def _explicit_event_coords(ev: Mapping[str, Any]) -> tuple[str | None, str | None]:
    p, obj = ev["payload"], ev["object"]
    if (tg := _s(p, "target")) and (m := _TARGET_RE.fullmatch(tg)): return m.group(1), m.group(2)
    o_drw, o_tid = ((m.group(1), m.group(2)) if (m := _TARGET_RE.fullmatch(oid)) else ((None, oid) if _TASK_RE.fullmatch(oid) else (None, None))) if obj.get("kind") == "task" and (oid := _s(obj, "id")) else (None, None)
    p_drw, p_tid = _s(p, "drawing_id"), _s(p, "task_id"); (p_drw, p_tid) = (p_drw or m.group(1), m.group(2)) if p_tid and (m := _TARGET_RE.fullmatch(p_tid)) else (p_drw, p_tid); return (p_drw or o_drw), (p_tid or o_tid)
def _task_key_from_event(ev: Mapping[str, Any], active_drw: str | None) -> str | None: drw, tid = _explicit_event_coords(ev); return f"{eff_drw}/{tid}" if tid and (eff_drw := drw or active_drw) else None
def _step_drawing_stack(etype: Any, p: Mapping[str, Any], reg_revs: set[tuple[str, int]], latest_revs: dict[str, int], active_revs: dict[str, int], open_stack: list[str]) -> tuple[str | None, int | None]:
    if etype == "drawing.validated" and (drw := _s(p, "drawing_id")) and type(rev := p.get("revision")) is int: prev = latest_revs.get(drw, 0); latest_revs[drw] = max(prev, rev); reg_revs.add((drw, rev)); return drw, prev
    if etype == "drawing.activated" and isinstance(d := p.get("drawing"), Mapping) and (drw := _s(d, "id")) and type(r := d.get("rev")) is int and (not reg_revs or (drw, r) in reg_revs): active_revs[drw] = r; (open_stack.remove(drw) if drw in open_stack else None); open_stack.append(drw); return drw, r
    if etype == "drawing.closed" and (drw := _s(p, "drawing_id")): (open_stack.remove(drw) if drw in open_stack else None); return drw, None
    return None, None
def _review_status(payload: Mapping[str, Any]) -> tuple[bool, bool, str]:
    verdict, counts, findings = (_s(payload, "verdict") or "").casefold(), (payload.get("counts") if isinstance(payload.get("counts"), Mapping) else {}), (payload.get("findings") if isinstance(payload.get("findings"), Sequence) and not isinstance(payload.get("findings"), (str, bytes)) else ())
    has_blocking = any(isinstance(k, str) and k.casefold() in _BLOCKING_SEVS and type(v) is int and v > 0 for k, v in counts.items()) or any(isinstance(it, Mapping) and (_s(it, "severity") or "").casefold() in _BLOCKING_SEVS and (_s(it, "status") or "open").casefold() not in _CLEARED_STATUSES for it in findings)
    return (True, False, f"review.received:{'P0/P1' if has_blocking else 'fail'}") if (verdict == "fail" or has_blocking) else ((False, True, f"review.received:{verdict}") if verdict in ("pass", "pass-with-notes") else (False, False, f"review.received:{verdict or 'unknown'}"))
def _ended_status(payload: Mapping[str, Any]) -> tuple[bool, bool, str]:
    outcome, ex = _s(payload, "outcome") or "", (payload.get("excerpt") if isinstance(payload.get("excerpt"), Mapping) else {}); term, reason = _s(ex, "terminal_state"), _s(ex, "reason")
    if reason == "E_PROGRESS_STALE" or term in ("channel_deferred", "argue_pending", "propose_pending"): return False, False, f"dispatch.ended:{'stale' if reason == 'E_PROGRESS_STALE' else term}"
    if term in NON_CONVERGENT_TERMINALS or outcome in ("error", "timeout"): return True, False, f"dispatch.ended:{term if term in NON_CONVERGENT_TERMINALS else outcome}"
    if outcome == "returned": ec = payload.get("exit_code"); return (True, False, "dispatch.ended:returned_error") if ((ec is not None and (type(ec) is not int or ec != 0)) or payload.get("error_class") is not None) else (False, True, f"dispatch.ended:{term or 'returned_ok'}")
    return False, False, f"dispatch.ended:{outcome or 'unknown'}"
def _parse_envelope_item(item: bytes | bytearray | Mapping[str, Any], idx: int) -> dict[str, Any]:
    path = f"/envelopes/{idx}"
    if isinstance(item, (bytes, bytearray)): raw = bytes(item)
    elif isinstance(item, Mapping):
        try: raw = canonical_bytes(_thaw(item))
        except (TypeError, ValueError, UnicodeEncodeError) as exc: raise ConvergenceError("E_TYPE_MISMATCH", path, f"envelope cannot be serialized: {exc}", "input_error") from exc
    else: raise ConvergenceError("E_TYPE_MISMATCH", path, "envelope must be bytes or mapping", "input_error")
    try: return supervisor_reconcile.parse_done_envelope(raw, path=path)
    except supervisor_reconcile.ReconcileError as exc: raise ConvergenceError(exc.code, exc.path, exc.message, "input_error") from exc
def _override_int(ordered: Sequence[Mapping[str, Any]], drawing_id: str | None, task_id: str | None, keys: tuple[str, ...], default: int, *, check_task: bool = True) -> int:
    for ev in reversed(ordered):
        if ev.get("type") != "operator.override" or not supervisor_authority._is_valid_prd_auth(ev["payload"].get("capability_ref")): continue
        scope = ev["payload"].get("scope") if isinstance(ev["payload"].get("scope"), Mapping) else {}
        if scope.get("drawing_id") not in (None, "*", drawing_id) or (check_task and scope.get("task_id") not in (None, "*", task_id)): continue
        if (hit := next((val for k in keys if type(val := scope.get(k)) is int and val >= 1), None)) is not None: return hit
    return default
def _build_wake_packet(task_key: str, count: int, threshold_k: int, round_keys: Sequence[str], evidence: Sequence[str], at_iso: str) -> dict[str, Any]: return {"actions": list(AMEND_ACTIONS), "at": at_iso, "count": count, "evidence": sorted({e for e in evidence if e}) or ["run/supervisor/ops.jsonl"], "reason": f"{task_key} reached cumulative non-convergence threshold K={threshold_k} (count={count}); unchanged resend forbidden", "resend_forbidden": True, "round_keys": list(round_keys), "schema": WAKE_SCHEMA, "stage": "dispatch", "target": task_key, "threshold_k": threshold_k, "trigger": "non_convergence"}
def _build_block_wake(target: str, blocked_code: str | None, reason: str, round_keys: Sequence[str], evidence: Sequence[str], at_iso: str, *, actions: Sequence[str] = ("escalate_human",)) -> dict[str, Any]: return {"actions": list(actions) or ["escalate_human"], "at": at_iso, "blocked_code": blocked_code, "evidence": sorted({e for e in evidence if e}) or ["run/supervisor/ops.jsonl"], "reason": _line(reason, "/wake/reason"), "resend_forbidden": True, "round_keys": list(round_keys), "schema": WAKE_SCHEMA, "stage": "dispatch", "target": target, "trigger": blocked_code or "block_resend_rejected"}
def _collect_dispatch_index(ordered: Sequence[Mapping[str, Any]]) -> tuple[dict[str, str], dict[str, dict[str, Any]]]:
    run_to_dispatch: dict[str, str] = {}; info: dict[str, dict[str, Any]] = {}; open_stack: list[str] = []; reg_revs: set[tuple[str, int]] = set(); latest_revs: dict[str, int] = {}; active_revs: dict[str, int] = {}
    for ev in ordered:
        etype, p = ev.get("type"), ev["payload"]; _step_drawing_stack(etype, p, reg_revs, latest_revs, active_revs, open_stack)
        if etype not in (ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED) or (did := _s(p, "dispatch_id")) is None: continue
        rec = info.setdefault(did, {"task_key": None, "req_seq": None, "start_seq": None, "anchor_at": None, "run_ids": [], "runner_parts": {}, "group_sig": None})
        if etype == ledger_core.DISPATCH_REQUESTED: rec["req_seq"], rec["task_key"], rec["anchor_at"] = (rec["req_seq"] or int(ev["seq"])), (rec["task_key"] or _task_key_from_event(ev, open_stack[-1] if open_stack else None)), (rec["anchor_at"] or _parse_iso_aware(ev.get("at")))
        else: rec["start_seq"], rec["anchor_at"] = int(ev["seq"]), (_parse_iso_aware(ev.get("at")) or rec["anchor_at"])
        runner = p.get("runner") if isinstance(p.get("runner"), Mapping) else {}; rec["runner_parts"].update(_group_parts(runner, fallback_group_id=_s(p, "group_id"))); rec["group_sig"] = _format_group_sig(rec["runner_parts"])
        if (rid := _s(runner, "run_id")) is not None:
            if (prev := run_to_dispatch.get(rid)) is not None and prev != did: raise ConvergenceError(WAKE_INVALID, f"/dispatch/{did}/run_id", f"run_id {rid!r} already bound to {prev}", "conflict")
            if rec["run_ids"] and rid not in rec["run_ids"]: raise ConvergenceError(WAKE_INVALID, f"/dispatch/{did}/run_id", f"dispatch {did} bound to conflicting run_ids {rec['run_ids'][0]!r} vs {rid!r}", "conflict")
            run_to_dispatch[rid] = did; (rec["run_ids"].append(rid) if rid not in rec["run_ids"] else None)
    return run_to_dispatch, info
def _resolve_envelopes(envelopes: Sequence[bytes | bytearray | Mapping[str, Any]], run_to_dispatch: Mapping[str, str], dispatch_info: Mapping[str, Mapping[str, Any]], future_runs: set[str], now: datetime) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    if isinstance(envelopes, (str, bytes, bytearray, Mapping)) or not isinstance(envelopes, Sequence): raise ConvergenceError("E_TYPE_MISMATCH", "/envelopes", "envelopes must be a sequence", "input_error")
    by_dispatch: dict[str, list[dict[str, Any]]] = {}; seen_run_bytes: dict[str, bytes] = {}; canonical_envs: list[dict[str, Any]] = []
    for idx, item in enumerate(envelopes):
        parsed = _parse_envelope_item(item, idx); rid = str(parsed["run_id"])
        if rid not in run_to_dispatch:
            if rid in future_runs: continue
            raise ConvergenceError(WAKE_INVALID, f"/envelopes/{idx}/run_id", f"unmapped envelope run_id {rid!r} has no verified dispatch.requested/dispatch.started mapping", "conflict")
        did = run_to_dispatch[rid]
        if isinstance(anchor_at := dispatch_info[did].get("anchor_at"), datetime):
            try: ended_at = anchor_at + timedelta(seconds=float(parsed["duration_s"]))
            except OverflowError as exc: raise ConvergenceError("E_TYPE_MISMATCH", f"/envelopes/{idx}/duration_s", "envelope duration_s overflows datetime range", "input_error") from exc
            if ledger_time_view.is_before(now, ended_at): continue
        if (exp_did := parsed.get("dispatch_id")) is not None and exp_did != did: raise ConvergenceError(WAKE_INVALID, f"/envelopes/{idx}/dispatch_id", f"envelope dispatch_id {exp_did!r} disagrees with run_id mapping {did!r}", "conflict")
        raw_canon = canonical_bytes(parsed)
        if (prev_bytes := seen_run_bytes.get(rid)) is not None:
            if prev_bytes != raw_canon: raise ConvergenceError(WAKE_INVALID, f"/envelopes/{idx}", f"conflicting duplicate envelope for run_id {rid!r}", "conflict")
            continue
        seen_run_bytes[rid] = raw_canon; canonical_envs.append(parsed); by_dispatch.setdefault(did, []).append(parsed)
    canonical_envs.sort(key=lambda e: str(e["run_id"])); return by_dispatch, canonical_envs
def _apply_signal(tstate: dict[str, dict[str, Any]], rounds: dict[str, dict[str, Any]], dispatch_info: Mapping[str, Mapping[str, Any]], did: str, tk: str, seq: int, at_str: str | None, *, nc: bool, ic: bool, sig: str, rid: str | None = None, run_id: str | None = None, ev_ref: str | None = None) -> None:
    st = tstate.setdefault(tk, _new_tstate())
    if (rd := rounds.get(did)) is None: rd = {"dispatch_id": did, "task_key": tk, "epoch": st["epoch"], "run_ids": list(dispatch_info.get(did, {}).get("run_ids", ())), "review_ids": [], "signals": [], "non_convergent": False, "intermediate_converged": False, "group_signature": dispatch_info.get(did, {}).get("group_sig"), "first_seq": seq, "last_at": at_str}; rounds[did] = rd; st["rounds"].append(did)
    (rd["run_ids"].append(run_id) if run_id and run_id not in rd["run_ids"] else None); (rd["review_ids"].append(rid) if rid and rid not in rd["review_ids"] else None); (rd["signals"].append(sig) if sig not in rd["signals"] else None); rd["last_at"] = at_str or rd["last_at"]; (st["evidence"].append(ev_ref) if ev_ref else None)
    if rd["epoch"] != st["epoch"]: (rd.update({"non_convergent": True, "intermediate_converged": False}) if nc else (rd.__setitem__("intermediate_converged", True) if ic and not rd["non_convergent"] else None)); return
    if nc: (st.__setitem__("interm", max(0, st["interm"] - 1)) if rd["intermediate_converged"] and not rd["non_convergent"] else None); rd["non_convergent"], rd["intermediate_converged"] = True, False; (st["failed"].append(did) if did not in st["failed"] else None)
    elif ic and not rd["non_convergent"] and not rd["intermediate_converged"]: rd["intermediate_converged"] = True; st["interm"] += 1
def _reset_task(tstate: dict[str, dict[str, Any]], key: str, kind: str, seq: int, *, accepted: bool = False) -> None: st = tstate.setdefault(key, _new_tstate()); had = bool(st["failed"]); st["epoch"] += 1; st["failed"], st["interm"] = [], 0; st["interventions"] = 0 if accepted else (st["interventions"] + int(had)); st["last_reset_kind"], st["last_reset_seq"] = kind, seq
def _checked_task_key(did: str, ev: Mapping[str, Any], dispatch_info: Mapping[str, Mapping[str, Any]], active_drw: str | None) -> str | None:
    if isinstance(disp_tk := dispatch_info.get(did, {}).get("task_key"), str):
        disp_drw, disp_tid = _split_task_key(disp_tk); ev_drw, ev_tid = _explicit_event_coords(ev)
        if (ev_drw is not None and disp_drw is not None and ev_drw != disp_drw) or (ev_tid is not None and disp_tid is not None and ev_tid != disp_tid): raise ConvergenceError(WAKE_INVALID, f"/dispatch/{did}/task", f"event coordinates ({ev_drw}, {ev_tid}) conflict with dispatch task {disp_tk!r}", "conflict")
        return disp_tk
    return _task_key_from_event(ev, active_drw)
def _record_task_selection(selected: dict[tuple[str, int], str], states: dict[tuple[str, int, str], str], active_revs: Mapping[str, int], etype: str, ev: Mapping[str, Any], active_drw: str | None) -> str | None:
    p, obj = ev["payload"], ev["object"]; drw, tid = _explicit_event_coords(ev); owner = drw or (_s(obj, "id") if obj.get("kind") == "drawing" else active_drw)
    if not owner or not tid: return None
    o_drw, o_tid = ((m.group(1), m.group(2)) if (m := _TARGET_RE.fullmatch(oid)) else ((None, oid) if _TASK_RE.fullmatch(oid) else (None, None))) if obj.get("kind") == "task" and (oid := _s(obj, "id")) else (None, None)
    if (o_drw and o_drw != owner) or (o_tid and o_tid != tid) or ((p_drw := _s(p, "drawing_id")) and p_drw != owner) or ("rev" in obj and "revision" in obj and obj["rev"] != obj["revision"]): return None
    raw_rev = obj.get("rev", obj.get("revision")) if obj.get("kind") in ("task", "drawing") else None; rev = raw_rev if type(raw_rev) is int else active_revs.get(owner); state = p.get("to") if etype == "task.unblocked" else _TASK_STATES.get(etype)
    if (etype == "task.unblocked" and (type(state) is not str or state not in flow_model.next_states(flow_model.BLOCKED, "task.unblocked"))) or state is None: return None
    if rev is not None: states[(owner, rev, tid)] = state; (selected.__setitem__((owner, rev), tid) if etype in ("task.activated", "task.repairing") or (etype == "task.unblocked" and state == flow_model.CURRENT) else None)
    return f"{owner}/{tid}"
def _current_selected_task(selected: Mapping[tuple[str, int], str], states: Mapping[tuple[str, int, str], str], drw: str, rev: int | None) -> str | None: return None if (rev is None or (tid := selected.get((drw, rev))) is None or states.get((drw, rev, tid)) in (flow_model.TERMINAL_STATES | {flow_model.PENDING})) else f"{drw}/{tid}"
def _active_selected_task(ordered: Sequence[Mapping[str, Any]], drw: str, rev: int | None) -> str | None:
    selected: dict[tuple[str, int], str] = {}; states: dict[tuple[str, int, str], str] = {}; active_revs: dict[str, int] = {}; latest_revs: dict[str, int] = {}; reg_revs: set[tuple[str, int]] = set(); open_stack: list[str] = []
    for ev in ordered:
        etype, p = ev.get("type"), ev["payload"]; _step_drawing_stack(etype, p, reg_revs, latest_revs, active_revs, open_stack)
        if isinstance(etype, str) and etype.startswith("task."): _record_task_selection(selected, states, active_revs, etype, ev, open_stack[-1] if open_stack else None)
    return _current_selected_task(selected, states, drw, rev if rev is not None else active_revs.get(drw))
def active_block_codes(events: Sequence[Mapping[str, Any]]) -> dict[int, str]:
    """Select tier-four task codes by event seq, preserving legacy unversioned replay."""
    codes_by_seq: dict[int, str] = {}
    for event in events:
        if event.get("type") != "task.blocked" or type(seq := event.get("seq")) is not int:
            continue
        payload, obj = event.get("payload"), event.get("object")
        if isinstance(obj, Mapping) and not ledger_shapes.block_code_table_violations(payload, object_kind=obj.get("kind")):
            codes_by_seq[seq] = payload["code"]
    return codes_by_seq
def _fold_timeline(ordered: Sequence[Mapping[str, Any]], dispatch_info: Mapping[str, Mapping[str, Any]], env_by_dispatch: dict[str, list[dict[str, Any]]]) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]], dict[str, BlockRecord], dict[str, set[str]]]:
    tstate: dict[str, dict[str, Any]] = {}; rounds: dict[str, dict[str, Any]] = {}; latest_revs: dict[str, int] = {}; active_revs: dict[str, int] = {}; reg_revs: set[tuple[str, int]] = set()
    open_stack: list[str] = []; preempted_by: dict[str, tuple[str, str | None]] = {}; selected: dict[tuple[str, int], str] = {}; states: dict[tuple[str, int, str], str] = {}; active_blocks: dict[str, BlockRecord] = {}; blocked_rounds: dict[str, set[str]] = {}; seen_rounds: dict[str, set[str]] = {}
    codes_by_seq = active_block_codes(ordered)
    def _flush_env(did: str, seq: int) -> None:
        if did not in env_by_dispatch or not isinstance(tk := dispatch_info.get(did, {}).get("task_key"), str): return
        for env in env_by_dispatch.pop(did): term = str(env["terminal_state"]); _apply_signal(tstate, rounds, dispatch_info, did, tk, seq, None, nc=term in NON_CONVERGENT_TERMINALS, ic=term in INTERMEDIATE_TERMINALS, sig=f"envelope:{term}", run_id=str(env["run_id"]), ev_ref=f"run/inbox/{env['run_id']}.done.json")
    for ev in ordered:
        etype, seq, at_str, p, active_drw = ev.get("type"), int(ev["seq"]), (ev.get("at") if isinstance(ev.get("at"), str) else None), ev["payload"], (open_stack[-1] if open_stack else None)
        drw_ev, aux = _step_drawing_stack(etype, p, reg_revs, latest_revs, active_revs, open_stack)
        if etype == "drawing.validated" and drw_ev and aux is not None and aux >= 1 and p["revision"] > aux: [_reset_task(tstate, tk, "amend_repair" if p.get("reason") == "repair" else "amend_drawing", seq) for tk in sorted(tstate) if tk.startswith(f"{drw_ev}/") and tstate[tk]["failed"]]
        elif etype == "drawing.activated" and drw_ev and active_drw is not None and active_drw != drw_ev: preempted_by[drw_ev] = (active_drw, _current_selected_task(selected, states, active_drw, active_revs.get(active_drw)))
        elif etype == "drawing.closed" and drw_ev:
            [active_blocks.pop(tk, None) for tk in [k for k in active_blocks if k.startswith(f"{drw_ev}/")]]
            if (preempted := preempted_by.pop(drw_ev, None)) is not None:
                main_drw, pre_task = preempted; raw_scope = p.get("scope") if isinstance(p.get("scope"), Sequence) and not isinstance(p.get("scope"), (str, bytes)) else ()
                [_reset_task(tstate, tk, "repair_drawing", seq) for tk in (sorted({item.strip() for item in raw_scope if isinstance(item, str) and _TARGET_RE.fullmatch(item.strip()) and item.strip().startswith(f"{main_drw}/")}) or ([pre_task] if pre_task else [])) if tk in tstate and tstate[tk]["failed"]]
        elif isinstance(etype, str) and etype.startswith("task.") and (tk := _record_task_selection(selected, states, active_revs, etype, ev, active_drw)):
            if etype == "task.accepted": _reset_task(tstate, tk, "task.accepted", seq, accepted=True)
            elif etype == "task.repairing": _reset_task(tstate, tk, "repair", seq)
            elif etype == "task.blocked" and (code := codes_by_seq.get(seq)) is not None: blocked_rounds.setdefault(tk, set()).update(seen_rounds.get(tk, ())); active_blocks[tk] = BlockRecord(tk, code, seq, _s(p, "reason") or code, tuple(sorted(blocked_rounds[tk])))
            elif etype == "task.unblocked":
                cap = p.get("capability_ref"); valid_op = type(cap) is str and ledger_core.PRD_AUTHORIZATION.fullmatch(cap.strip()) is not None
                if valid_op: active_blocks.pop(tk, None); _reset_task(tstate, tk, "task.unblocked", seq, accepted=True)
                elif p.get("to") == flow_model.REPAIRING and tk not in active_blocks: _reset_task(tstate, tk, "task.unblocked", seq, accepted=False)
        elif etype == ledger_core.DISPATCH_REQUESTED and (did := _s(p, "dispatch_id")):
            if isinstance(tk := (meta := dispatch_info.get(did, {})).get("task_key"), str):
                st = tstate.setdefault(tk, _new_tstate()); seen_rounds.setdefault(tk, set()).add(did); (blocked_rounds.setdefault(tk, set()).add(did) if tk in active_blocks else None); (_reset_task(tstate, tk, "switch_group", seq) if _is_group_changed(st["last_group"], meta.get("group_sig")) and st["failed"] else None); (st.__setitem__("last_group", meta["group_sig"]) if meta.get("group_sig") is not None else None); _apply_signal(tstate, rounds, dispatch_info, did, tk, seq, at_str, nc=False, ic=False, sig="dispatch.requested", ev_ref=f"dispatch:{did}"); (_flush_env(did, seq) if meta.get("start_seq") is None else None)
        elif etype == ledger_core.DISPATCH_STARTED and (did := _s(p, "dispatch_id")):
            if isinstance(tk := (meta := dispatch_info.get(did, {})).get("task_key"), str): seen_rounds.setdefault(tk, set()).add(did); (blocked_rounds.setdefault(tk, set()).add(did) if tk in active_blocks else None); (tstate.setdefault(tk, _new_tstate()).__setitem__("last_group", meta["group_sig"]) if meta.get("group_sig") is not None else None); _apply_signal(tstate, rounds, dispatch_info, did, tk, seq, at_str, nc=False, ic=False, sig="dispatch.started")
            _flush_env(did, seq)
        elif etype == ledger_core.DISPATCH_ENDED and (did := _s(p, "dispatch_id")):
            if isinstance(tk := _checked_task_key(did, ev, dispatch_info, active_drw), str):
                seen_rounds.setdefault(tk, set()).add(did); nc, ic, sig = _ended_status(p); ex = p.get("excerpt") if isinstance(p.get("excerpt"), Mapping) else {}; _apply_signal(tstate, rounds, dispatch_info, did, tk, seq, at_str, nc=nc, ic=ic, sig=sig, ev_ref=_s(ex, "envelope_path") or f"dispatch:{did}")
                if isinstance(bc := _s(p, "blocked_code"), str) and bc.startswith("BLOCK_"): blocked_rounds.setdefault(tk, set()).update(seen_rounds[tk]); active_blocks[tk] = BlockRecord(tk, bc, seq, _s(p, "reason") or bc, tuple(sorted(blocked_rounds[tk])))
        elif etype == "review.received" and (did := _s(p, "dispatch_id")):
            if isinstance(tk := _checked_task_key(did, ev, dispatch_info, active_drw), str): nc, ic, sig = _review_status(p); rid = _s(p, "review_id"); rep = p.get("report") if isinstance(p.get("report"), Mapping) else {}; _apply_signal(tstate, rounds, dispatch_info, did, tk, seq, at_str, nc=nc, ic=ic, sig=sig, rid=rid, ev_ref=_s(rep, "path") or (f"review:{rid}" if rid else None))
    [(_flush_env(rem_did, int(dispatch_info[rem_did].get("start_seq") or dispatch_info[rem_did].get("req_seq") or 0))) for rem_did in sorted(list(env_by_dispatch))]; return tstate, rounds, active_blocks, blocked_rounds
def _fold_full(events: Sequence[Mapping[str, Any]], *, now: datetime, envelopes: Sequence[bytes | bytearray | Mapping[str, Any]] = (), k: int | None = None) -> tuple[LadderSnapshot, list[Mapping[str, Any]], dict[str, BlockRecord], dict[str, set[str]]]:
    moment = _check_aware(now)
    if k is not None and (type(k) is not int or k < 1): raise ConvergenceError(FIELD_RANGE, "/k", "threshold k must be a positive integer", "input_error")
    ordered, future_runs = _partition_events(events, now=moment); run_to_dispatch, dispatch_info = _collect_dispatch_index(ordered); env_by_dispatch, canonical_envs = _resolve_envelopes(envelopes, run_to_dispatch, dispatch_info, future_runs, moment)
    tstate, rounds, active_blocks, blocked_rounds = _fold_timeline(ordered, dispatch_info, env_by_dispatch); at_iso, head_seq, tasks_out = moment.isoformat(), (int(ordered[-1]["seq"]) if ordered else 0), {}
    for tk in sorted(tstate):
        st = tstate[tk]; drw_k, tid_k = _split_task_key(tk); thresh = k if k is not None else _override_int(ordered, drw_k, tid_k, ("repair_rounds", "convergence_k", "k"), DEFAULT_CONVERGENCE_K); failed_keys = tuple(st["failed"]); count = len(failed_keys); tripped = count >= thresh
        r_objs = tuple(RoundRecord(r["dispatch_id"], r["task_key"], r["epoch"], tuple(r["run_ids"]), tuple(r["review_ids"]), tuple(r["signals"]), r["non_convergent"], r["intermediate_converged"], r["group_signature"], r["first_seq"], r["last_at"]) for did in st["rounds"] for r in (rounds[did],))
        tasks_out[tk] = TaskConvergence(tk, drw_k, tid_k, thresh, count, failed_keys, st["interm"], st["interventions"], st["last_reset_kind"], st["last_reset_seq"], tripped, tripped, st["last_group"], r_objs, _build_wake_packet(tk, count, thresh, failed_keys, st["evidence"], at_iso) if tripped else None)
    in_hash = sha256_hex(canonical_bytes({"at": at_iso, "envelopes": [_thaw(e) for e in canonical_envs], "events": [{"actor": _thaw(e.get("actor")), "at": e.get("at"), "cause_seq": e.get("cause_seq"), "object": _thaw(e.get("object")), "payload": _thaw(e.get("payload")), "seq": e.get("seq"), "type": e.get("type")} for e in ordered], "k": k}))
    return LadderSnapshot(at_iso, head_seq, k if k is not None else DEFAULT_CONVERGENCE_K, MappingProxyType(dict(sorted(run_to_dispatch.items()))), MappingProxyType(tasks_out), in_hash), ordered, active_blocks, blocked_rounds
def _plan_repair_drawing(ordered: Sequence[Mapping[str, Any]], drw: str, tid: str | None, repair_pin: supervisor_queue.DrawingPin | None, pending: Sequence[supervisor_queue.DrawingPin], dependencies: Callable[[supervisor_queue.DrawingPin], frozenset[str]] | None, target: str, reason: str, at_iso: str) -> AmendPlan:
    if not isinstance(repair_pin, supervisor_queue.DrawingPin): raise ConvergenceError(FIELD_RANGE, "/amend/repair_pin", "repair_drawing requires a DrawingPin", "input_error")
    try: facts = supervisor_queue.drawing_facts([dict(ev) for ev in ordered])
    except (KeyError, TypeError, ValueError) as exc: raise ConvergenceError(QUEUE_INVALID, "/amend/repair_pin", f"invalid drawing history: {exc}", "input_error") from exc
    if facts.active is None or facts.active.drawing_id != drw: raise ConvergenceError(QUEUE_INVALID, "/amend/repair_pin" if facts.active is None else "/amend/drawing_id", "there is no active drawing to preempt" if facts.active is None else f"target drawing {drw} is not the active drawing {facts.active.drawing_id}", "conflict")
    active_task = _active_selected_task(ordered, drw, facts.active.revision)
    if tid is not None and active_task != target: raise ConvergenceError(QUEUE_INVALID, "/amend/task_id", f"target task {target} is not the active task {active_task!r} on {drw}", "conflict")
    if repair_pin.drawing_id in facts.closed or any(it.drawing_id == repair_pin.drawing_id for it in (*facts.open_drawings, *pending)): raise ConvergenceError(QUEUE_INVALID, "/amend/repair_pin", f"{repair_pin.drawing_id} is already active, pending or closed", "conflict")
    if facts.registered.get((repair_pin.drawing_id, repair_pin.revision)) != repair_pin: raise ConvergenceError(QUEUE_INVALID, "/amend/repair_pin", f"{repair_pin.drawing_id} rev {repair_pin.revision} is not registered with matching hash", "conflict")
    try: supervisor_queue.check_order((repair_pin, *facts.open_drawings, *pending), facts.closed, dependencies or (lambda _p: frozenset()))
    except supervisor_queue.QueueError as exc: raise ConvergenceError(exc.code, "/amend/repair_pin", exc.detail, exc.kind) from exc
    return AmendPlan("repair_drawing", target, True, AMEND_ACTION_SPECS["repair_drawing"]["cli"], reason, (_planned("drawing.activated", "supervisor", {"kind": "drawing", "id": repair_pin.drawing_id, "rev": repair_pin.revision}, {"drawing": {"id": repair_pin.drawing_id, "rev": repair_pin.revision}}, at=at_iso),), {"preempted_drawing": facts.active.drawing_id, "repair_drawing": repair_pin.drawing_id, "repair_revision": repair_pin.revision, "target_task": active_task}, at_iso)
def _plan_defer_task(ordered: Sequence[Mapping[str, Any]], drw: str, tid: str | None, resume_after: str | None, capability_ref: str | None, target: str, reason: str, at_iso: str) -> AmendPlan:
    if tid is None: raise ConvergenceError(FIELD_RANGE, "/amend/task_id", "defer_task requires task_id", "input_error")
    dep, cap = _line(resume_after, "/amend/resume_after"), _line(capability_ref, "/amend/capability_ref")
    if dep == tid: raise ConvergenceError(FIELD_RANGE, "/amend/resume_after", "resume_after cannot reference the deferred task itself", "business_reject")
    ctx = deferred_resume.DrawingContext(); [ctx.record(dict(row)) for row in ordered]; obj, payload = {"kind": "task", "id": target}, {"capability_ref": cap, "drawing_id": drw, "kind": "deferred", "reason": reason, "resume_after": dep, "task_id": tid}; reg = ctx.task_registration(obj, payload)
    if (issue := flow_model.validate_skip_payload(payload, reg.registration["task_ids"] if reg is not None else ())) is not None: raise ConvergenceError(issue.code, "/amend/resume_after", issue.detail, "business_reject")
    return AmendPlan("defer_task", target, False, AMEND_ACTION_SPECS["defer_task"]["cli"], reason, (_planned("task.skipped", "supervisor", obj, payload, at=at_iso),), {"drawing_id": drw, "resume_after": dep, "task_id": tid}, at_iso)
def _check_judge_scope(action: supervisor_judge.JudgeAction, key: str) -> None:
    drw_k, tid_k = _split_task_key(key); p = action.payload; t_drw, t_tid = _split_task_key(action.target)
    if (t_drw and drw_k and t_drw != drw_k) or (t_tid and tid_k and t_tid != tid_k): raise ConvergenceError(FIELD_RANGE, "/judge/action/target", f"judge action target {action.target!r} conflicts with tripped task {key!r}", "input_error")
    if (p_drw := _s(p, "drawing_id")) and drw_k and p_drw != drw_k: raise ConvergenceError(FIELD_RANGE, "/judge/action/payload/drawing_id", f"payload drawing_id {p_drw!r} conflicts with {drw_k!r}", "input_error")
    if (p_tid := _s(p, "task_id")) and tid_k and p_tid not in (tid_k, key): raise ConvergenceError(FIELD_RANGE, "/judge/action/payload/task_id", f"payload task_id {p_tid!r} conflicts with {tid_k!r}", "input_error")
def _gate_hash(payload: Mapping[str, Any]) -> str: return sha256_hex(canonical_bytes(_thaw(payload)))
def _canon_kw(val: Any) -> Any: return {"drawing_hash": val.drawing_hash, "drawing_id": val.drawing_id, "revision": val.revision} if isinstance(val, supervisor_queue.DrawingPin) else ("<callable>" if callable(val) else ({str(k): _canon_kw(v) for k, v in sorted(val.items(), key=lambda kv: str(kv[0]))} if isinstance(val, Mapping) else ([_canon_kw(i) for i in val] if isinstance(val, (list, tuple)) else val)))
def _budget_from_ordered(ordered: Sequence[Mapping[str, Any]], drw: str) -> AmendBudgetState: frozen, used = supervisor_authority._drawing_work_facts(ordered, drw); budget = supervisor_authority.effective_amend_budget(ordered, drw); return AmendBudgetState(drw, used, budget, used >= budget, tuple(sorted(frozen)))
def _block_authority_record(request: supervisor_authority.AuthorityRequest, dec: supervisor_authority.AuthorityDecision, ordered: Sequence[Mapping[str, Any]], *, evidence: Sequence[supervisor_authority.EvidenceRef | Mapping[str, Any]], ledger_segment: str, drw: str, tid: str, bcode: str | None, detail: str, violations: tuple[str, ...], add_blocked_ev: bool, idempotency_key: str | None, attempted_type: str = "drawing.validated", error_code: str = AMEND_OUT_OF_SCOPE) -> supervisor_authority.AdjudicationRecord:
    sa, tk = supervisor_authority, f"{drw}/{tid}"; ev_refs, snap = sa._validate_evidence_refs(evidence), sa._derive_snapshot(ordered, ledger_segment=sa._validate_segment(ledger_segment), drawing_id=drw, task_id=tid)
    dec_evs: tuple[supervisor_judge.PlannedEvent, ...] = (sa._denied_event(attempted_type=attempted_type, actor_role=dec.actor_role, actor_id=dec.actor_id, obj_kind="task", obj_id=tk, reason=detail, at=dec.at),) + ((_blocked_task_event(drw, tid, bcode, detail, f"operator decision required on {tk} after repeated post-intervention non-convergence", f"keep {tk} blocked ({bcode}) pending human decision", at=dec.at),) if add_blocked_ev else ())
    new_dec = sa.AuthorityDecision(False, "convergence_block", request.action, dec.actor_role, dec.actor_id, dec.target, detail, dec.at, dec.input_hash, error_code, "business_reject", bcode, violations, dec_evs); summary = sa._clip(f"{request.action}({error_code}): {detail}"); tag = f"[op:{sha256_hex(sa._non_empty_line(idempotency_key, '/idempotency_key').encode('utf-8'))[:16]}] " if idempotency_key is not None else ""
    planned = tuple(sa._planned_event(ev.event_type, ev.actor_role, dict(ev.obj), {**ev.payload, "reason": sa._clip(f"{tag}{ev.payload['reason']}")}, at=ev.at) for ev in dec_evs) if tag else dec_evs; rec_hash = sa._canonical_sha256({"decision_hash": new_dec.input_hash, "evidence": [e.to_dict() for e in ev_refs], "ledger_events": [ev.to_dict() for ev in planned], "snapshot": snap.to_dict(), "summary": summary}, "/adjudication")
    return sa.AdjudicationRecord(False, request.action, summary, snap, ev_refs, new_dec, planned, "warn", "supervisor.authority.denied", {"action": request.action, "actor_id": new_dec.actor_id, "actor_role": new_dec.actor_role, "allowed": False, "blocked_code": bcode, "error_code": error_code, "evidence": [e.to_dict() for e in ev_refs], "input_hash": rec_hash, "snapshot": snap.to_dict(), "summary": summary, "target": new_dec.target, "zone": new_dec.zone}, dec.at, rec_hash)
def _gate_dec(allowed: bool, stop: bool, tk: str, reason: str, at_iso: str, in_hash: str, budget: AmendBudgetState, counts: tuple[int, int, int], bkeys: tuple[str, ...], *, err: str | None = None, kind: Category | None = None, bcode: str | None = None, auto: bool = False, evs: tuple[supervisor_judge.PlannedEvent, ...] = (), wake: dict[str, Any] | None = None, level: str = "info", ops_ev: str = "supervisor.convergence.checked") -> GateDecision: return GateDecision(allowed, stop, tk, reason, at_iso, in_hash, err, kind, bcode, auto, budget.used_amends, budget.effective_budget, counts[0], counts[1], counts[2], bkeys, evs, wake, level, ops_ev)
class ConvergenceLadder:
    """REQ-179 纯域未收敛阶梯状态机：dispatch_id 轮键去重、累计 K 熔断、amend 闭集与 repair/deferred 路径。"""
    def fold(self, events: Sequence[Mapping[str, Any]], *, now: datetime, envelopes: Sequence[bytes | bytearray | Mapping[str, Any]] = (), k: int | None = None) -> LadderSnapshot: return _fold_full(events, now=now, envelopes=envelopes, k=k)[0]
    def check_resend(self, snapshot: LadderSnapshot, *, task_key: str, group_signature: str | None = None, allow_group_switch: bool = False) -> ResendDecision:
        key = _line(task_key, "/task_key"); state = snapshot.tasks.get(key)
        if state is None or not state.tripped: return ResendDecision(True, key, 0 if state is None else state.non_convergent_count, snapshot.default_k if state is None else state.threshold_k, reason="below_threshold")
        if allow_group_switch and _is_group_changed(state.last_group_signature, group_signature): return ResendDecision(True, key, state.non_convergent_count, state.threshold_k, reason="switch_group_intervention")
        return ResendDecision(False, key, state.non_convergent_count, state.threshold_k, WAKE_INVALID, "business_reject", f"unchanged resend forbidden for {key}: cumulative non-convergence {state.non_convergent_count} >= K={state.threshold_k}", None if state.wake_packet is None else dict(state.wake_packet), AMEND_ACTIONS)
    def guard_resend(self, snapshot: LadderSnapshot, *, task_key: str, group_signature: str | None = None, allow_group_switch: bool = False) -> ResendDecision:
        dec = self.check_resend(snapshot, task_key=task_key, group_signature=group_signature, allow_group_switch=allow_group_switch)
        if not dec.allowed: raise ConvergenceError(WAKE_INVALID, f"/task/{dec.task_key}", dec.reason, "business_reject", wake_packet=dec.wake_packet)
        return dec
    def evaluate_judge_action(self, judge: supervisor_judge.SupervisorJudge, context: supervisor_judge.JudgeContext, *, snapshot: LadderSnapshot, task_key: str | None = None) -> tuple[supervisor_judge.JudgeAction | None, ResendDecision]:
        supervisor_judge.validate_judge_instance(judge); action = supervisor_judge.validate_judge_action(judge.decide(context)); key = task_key or context.current_task or ""
        if not key or (state := snapshot.tasks.get(key)) is None or not state.tripped: return action, (self.check_resend(snapshot, task_key=key) if key else ResendDecision(True, "", 0, snapshot.default_k, reason="no_task_scope"))
        if action is None: raise ConvergenceError(WAKE_INVALID, f"/task/{key}", f"tripped task {key} requires structured amend/convergence intervention", "business_reject", wake_packet=state.wake_packet)
        _check_judge_scope(action, key)
        if action.kind == "select_channel": return action, self.guard_resend(snapshot, task_key=key, group_signature=_format_group_sig(_group_parts(action.payload, fallback_group_id=_s(action.payload, "group"))), allow_group_switch=True)
        return action, ResendDecision(True, key, state.non_convergent_count, state.threshold_k, reason=f"judge_intervention:{action.kind}", allowed_actions=AMEND_ACTIONS)
    def validate_amend_action(self, action: str) -> Mapping[str, Any]:
        if type(action) is not str or action not in _AMEND_ACTION_SET: raise ConvergenceError(FIELD_RANGE, "/amend/action", f"unknown convergence amend action {action!r}", "input_error")
        return AMEND_ACTION_SPECS[action]
    def plan_amend_action(self, action: str, *, events: Sequence[Mapping[str, Any]], now: datetime, drawing_id: str, reason: str, task_id: str | None = None, capability_ref: str | None = None, repair_pin: supervisor_queue.DrawingPin | None = None, pending: Sequence[supervisor_queue.DrawingPin] = (), dependencies: Callable[[supervisor_queue.DrawingPin], frozenset[str]] | None = None, resume_after: str | None = None, new_group: str | None = None, blocked_code: str = BLOCK_CONFIRM_REQUIRED, suggested_action: str | None = None, default_if_ignored: str | None = None, debt_summary: str | None = None) -> AmendPlan:
        spec = self.validate_amend_action(action); moment = _check_aware(now); at_iso = moment.isoformat(); drw, clean_reason = _line(drawing_id, "/amend/drawing_id"), _line(reason, "/amend/reason")
        if _DRAWING_RE.fullmatch(drw) is None: raise ConvergenceError(FIELD_RANGE, "/amend/drawing_id", f"invalid drawing_id {drw!r}", "input_error")
        tid = None if task_id is None else _line(task_id, "/amend/task_id")
        if tid is not None and _TASK_RE.fullmatch(tid) is None: raise ConvergenceError(FIELD_RANGE, "/amend/task_id", f"invalid task_id {tid!r}", "input_error")
        target = f"{drw}/{tid}" if tid else drw; ordered, _ = _partition_events(events, now=moment)
        if action == "repair_drawing": return _plan_repair_drawing(ordered, drw, tid, repair_pin, pending, dependencies, target, clean_reason, at_iso)
        if action == "defer_task": return _plan_defer_task(ordered, drw, tid, resume_after, capability_ref, target, clean_reason, at_iso)
        if action == "amend_repair": return AmendPlan(action, target, True, spec["cli"], clean_reason, (_planned("task.repairing", "supervisor", {"kind": "task", "id": target}, {"drawing_id": drw, "reason": clean_reason, "task_id": tid} | ({"capability_ref": _line(capability_ref, "/amend/capability_ref")} if capability_ref else {}), at=at_iso),) if tid else (), {"drawing_id": drw, "reason_kind": "repair", "task_id": tid}, at_iso)
        if action == "switch_group":
            grp = _line(new_group, "/amend/new_group")
            if tid and (snap_t := self.fold(ordered, now=moment).tasks.get(target)) is not None and snap_t.last_group_signature is not None and not _is_group_changed(snap_t.last_group_signature, grp): raise ConvergenceError(WAKE_INVALID, "/amend/new_group", f"switch_group must choose a different group than {grp!r}", "business_reject", wake_packet=snap_t.wake_packet)
            return AmendPlan(action, target, True, spec["cli"], clean_reason, (), {"drawing_id": drw, "new_group": grp, "task_id": tid}, at_iso)
        if action == "escalate_human":
            if tid is None: raise ConvergenceError(FIELD_RANGE, "/amend/task_id", "escalate_human requires task_id", "input_error")
            return AmendPlan(action, target, False, spec["cli"], clean_reason, (_blocked_task_event(drw, tid, blocked_code, clean_reason, suggested_action or f"operator decision required for {target}", default_if_ignored or f"keep {target} blocked pending human decision", at=at_iso),), {"blocked_code": blocked_code, "target": target}, at_iso)
        if action == "record_debt": return AmendPlan(action, target, False, spec["cli"], clean_reason, (), {"debt_entry": {"artifact": target, "status": "open", "summary": _line(debt_summary or clean_reason, "/amend/debt_summary")}}, at_iso)
        return AmendPlan(action, target, bool(spec["resets_counter"]), spec["cli"], clean_reason, (), {"drawing_id": drw, "task_id": tid}, at_iso)
    def evaluate_deferred_windows(self, events: Sequence[Mapping[str, Any]], *, now: datetime, stage: str = "dispatch", debt_items: Sequence[Mapping[str, Any]] = (), milestone_for: Callable[[dict[str, Any]], str | None] | None = None) -> DeferredWindowStatus:
        moment = _check_aware(now); ordered, _ = _partition_events(events, now=moment); dict_events = [dict(ev) for ev in ordered]
        if isinstance(debt_items, (str, bytes)) or not isinstance(debt_items, Sequence): raise ConvergenceError(FIELD_RANGE, "/debt_items", "debt_items must be a sequence of mappings", "input_error")
        scopes = deferred_resume.task_scopes(dict_events, {int(ev["seq"]) for ev in dict_events}); hints = tuple(deferred_resume.resume_hints(dict_events, scopes, milestone_for or (lambda _reg: None)))
        open_debts = tuple(_thaw(item) for item in debt_items if isinstance(item, Mapping) and str(item.get("status") or "open").casefold() == "open"); prompt = bool(hints) or (stage == "close" and bool(open_debts))
        return DeferredWindowStatus(moment.isoformat(), stage, hints, prompt, open_debts, "deferred_resume_ready" if hints else ("stage_close_debt_clearance" if prompt else "no_window_triggered"))
    def plan_deferred_resume(self, events: Sequence[Mapping[str, Any]], *, drawing_id: str, task_id: str, capability_ref: str, reason: str, now: datetime) -> supervisor_judge.PlannedEvent:
        moment = _check_aware(now); drw, tid, cap, clean_reason = _line(drawing_id, "/drawing_id"), _line(task_id, "/task_id"), _line(capability_ref, "/capability_ref"), _line(reason, "/reason")
        if not any(h["drawing_id"] == drw and h["task_id"] == tid for h in self.evaluate_deferred_windows(events, now=moment).resume_hints): raise ConvergenceError(FIELD_RANGE, f"/deferred/{drw}/{tid}", f"deferred task {drw}/{tid} has no active resume_after acceptance window", "business_reject")
        return _planned("task.resumed", "supervisor", {"kind": "task", "id": f"{drw}/{tid}"}, {"capability_ref": cap, "drawing_id": drw, "reason": clean_reason, "task_id": tid}, at=moment.isoformat())
class ConvergenceAuthorityGate:
    """REQ-179 / T05 集成守卫：介入归零再达 K 自动转 task.blocked、改图预算撞 REQ-39 上限 BLOCK_AMEND_BUDGET 停机与 BLOCK_* 防绕过重派。"""
    def __init__(self, ladder: ConvergenceLadder | None = None, policy: supervisor_authority.AuthorityPolicy | None = None, recorder: supervisor_authority.AdjudicationRecorder | None = None) -> None:
        self.ladder = ladder if ladder is not None else ConvergenceLadder(); self.policy = policy if policy is not None else (recorder.policy if recorder is not None else supervisor_authority.AuthorityPolicy()); self.recorder = recorder if recorder is not None else supervisor_authority.AdjudicationRecorder(self.policy)
    def amend_budget_state(self, events: Sequence[Mapping[str, Any]], *, drawing_id: str, now: datetime) -> AmendBudgetState:
        moment = _check_aware(now); drw = _line(drawing_id, "/drawing_id")
        if _DRAWING_RE.fullmatch(drw) is None: raise ConvergenceError(FIELD_RANGE, "/drawing_id", f"invalid drawing_id {drw!r}", "input_error")
        return _budget_from_ordered(_partition_events(events, now=moment)[0], drw)
    def block_state(self, events: Sequence[Mapping[str, Any]], *, task_key: str, now: datetime) -> tuple[BlockRecord | None, tuple[str, ...]]:
        tk = _line(task_key, "/task_key")
        if _TARGET_RE.fullmatch(tk) is None: raise ConvergenceError(FIELD_RANGE, "/task_key", f"expected DRW-xxxx/Txx target, got {tk!r}", "input_error")
        _, _, active_blocks, blocked_rounds = _fold_full(events, now=now); return active_blocks.get(tk), tuple(sorted(blocked_rounds.get(tk, ())))
    def evaluate_task(self, events: Sequence[Mapping[str, Any]], *, target: str, now: datetime, envelopes: Sequence[bytes | bytearray | Mapping[str, Any]] = (), dispatch_id: str | None = None, group_signature: str | None = None, allow_group_switch: bool = False, k: int | None = None) -> GateDecision:
        tk = _line(target, "/target"); drw, tid = _split_task_key(tk)
        if drw is None or tid is None: raise ConvergenceError(FIELD_RANGE, "/target", f"expected DRW-xxxx/Txx target, got {tk!r}", "input_error")
        did = None if dispatch_id is None else _line(dispatch_id, "/dispatch_id"); snap, ordered, active_blocks, blocked_rounds = _fold_full(events, now=now, envelopes=envelopes, k=k); at_iso, budget, blk, bkeys = snap.at, _budget_from_ordered(ordered, drw), active_blocks.get(tk), tuple(sorted(blocked_rounds.get(tk, ())))
        st = snap.tasks.get(tk); cts = (0, snap.default_k, 0) if st is None else (st.non_convergent_count, st.threshold_k, st.intervention_count); in_hash = _gate_hash({"allow_group_switch": allow_group_switch, "at": at_iso, "blocked": None if blk is None else blk.to_dict(), "blocked_keys": list(bkeys), "budget": budget.to_dict(), "dispatch_id": did, "group_signature": group_signature, "ladder_hash": snap.input_hash, "target": tk})
        if blk is not None: reason = f"{tk} is blocked ({blk.blocked_code}); resend/auto-dispatch forbidden until legal task.unblocked ({'round_key=' + did if did else 'auto_dispatch'})"; return _gate_dec(False, True, tk, reason, at_iso, in_hash, budget, cts, bkeys, err=AMEND_OUT_OF_SCOPE, kind="business_reject", bcode=blk.blocked_code, wake=_build_block_wake(tk, blk.blocked_code, reason, bkeys, (), at_iso), level="warn", ops_ev="supervisor.convergence.rejected")
        if did is not None and did in bkeys: reason = f"round key {did!r} for {tk} is permanently forbidden after prior BLOCK_*; unchanged resend rejected"; return _gate_dec(False, True, tk, reason, at_iso, in_hash, budget, cts, bkeys, err=AMEND_OUT_OF_SCOPE, kind="business_reject", wake=_build_block_wake(tk, None, reason, bkeys, (), at_iso), level="warn", ops_ev="supervisor.convergence.rejected")
        if st is not None and st.tripped and cts[2] >= 1:
            all_keys = tuple(sorted(set(bkeys) | set(st.failed_round_keys))); reason = f"{tk} reached cumulative non-convergence K={cts[1]} again after {cts[2]} intervention(s) (count={cts[0]}); auto-blocking task"; ev = _blocked_task_event(drw, tid, BLOCK_CONFIRM_REQUIRED, reason, f"operator decision required: inspect post-intervention non-convergence on {tk} before unblocking", f"keep {tk} blocked ({BLOCK_CONFIRM_REQUIRED}) pending human decision", at=at_iso)
            return _gate_dec(False, True, tk, reason, at_iso, in_hash, budget, cts, all_keys, err=AMEND_OUT_OF_SCOPE, kind="business_reject", bcode=BLOCK_CONFIRM_REQUIRED, auto=True, evs=(ev,), wake=_build_block_wake(tk, BLOCK_CONFIRM_REQUIRED, reason, all_keys, (st.wake_packet or {}).get("evidence", ()), at_iso), level="warn", ops_ev="supervisor.convergence.blocked")
        if st is not None and st.tripped and not (rdec := self.ladder.check_resend(snap, task_key=tk, group_signature=group_signature, allow_group_switch=allow_group_switch)).allowed: return _gate_dec(False, True, tk, rdec.reason, at_iso, in_hash, budget, cts, bkeys, err=WAKE_INVALID, kind="business_reject", wake=rdec.wake_packet, level="warn", ops_ev="supervisor.convergence.tripped")
        return _gate_dec(True, False, tk, "allowed", at_iso, in_hash, budget, cts, bkeys)
    def guard_dispatch(self, events: Sequence[Mapping[str, Any]], *, target: str, now: datetime, envelopes: Sequence[bytes | bytearray | Mapping[str, Any]] = (), dispatch_id: str | None = None, group_signature: str | None = None, allow_group_switch: bool = False, k: int | None = None) -> GateDecision:
        dec = self.evaluate_task(events, target=target, now=now, envelopes=envelopes, dispatch_id=dispatch_id, group_signature=group_signature, allow_group_switch=allow_group_switch, k=k)
        if not dec.allowed: raise ConvergenceError(dec.error_code or AMEND_OUT_OF_SCOPE, f"/task/{dec.target}", dec.reason, dec.error_kind or "business_reject", wake_packet=dec.wake_packet)
        return dec
    def evaluate_amend(self, action: str, *, events: Sequence[Mapping[str, Any]], now: datetime, drawing_id: str, reason: str, task_id: str | None = None, actor_role: str = "supervisor", envelopes: Sequence[bytes | bytearray | Mapping[str, Any]] = (), k: int | None = None, **kwargs: Any) -> tuple[AmendPlan | None, GateDecision]:
        self.ladder.validate_amend_action(action); moment = _check_aware(now); drw, clean_reason = _line(drawing_id, "/amend/drawing_id"), _line(reason, "/amend/reason")
        if _DRAWING_RE.fullmatch(drw) is None or actor_role not in supervisor_authority.ACTOR_ROLES: raise ConvergenceError(FIELD_RANGE, "/amend/drawing_id" if _DRAWING_RE.fullmatch(drw) is None else "/amend/actor_role", "invalid drawing_id or actor_role", "input_error")
        tid = None if task_id is None else _line(task_id, "/amend/task_id")
        if tid is not None and _TASK_RE.fullmatch(tid) is None: raise ConvergenceError(FIELD_RANGE, "/amend/task_id", f"invalid task_id {tid!r}", "input_error")
        snap, ordered, active_blocks, blocked_rounds = _fold_full(events, now=moment, envelopes=envelopes, k=k); at_iso, budget = snap.at, _budget_from_ordered(ordered, drw); active_task = _active_selected_task(ordered, drw, None); eff_tid = tid or (_split_task_key(active_task)[1] if active_task else None); tk = f"{drw}/{eff_tid}" if eff_tid else drw
        blk, bkeys = (active_blocks.get(tk), tuple(sorted(blocked_rounds.get(tk, ())))) if eff_tid else (None, ()); st = snap.tasks.get(tk) if eff_tid else None; cts = (0, snap.default_k, 0) if st is None else (st.non_convergent_count, st.threshold_k, st.intervention_count); in_hash = _gate_hash({"action": action, "actor_role": actor_role, "at": at_iso, "blocked": None if blk is None else blk.to_dict(), "budget": budget.to_dict(), "drawing_id": drw, "kwargs": _canon_kw(kwargs), "ladder_hash": snap.input_hash, "reason": clean_reason, "target": tk, "task_id": tid})
        if action in ("amend_drawing", "amend_repair") and actor_role != "operator" and budget.exhausted:
            msg = f"REQ-39 amend budget exhausted for {drw} ({budget.used_amends}/{budget.effective_budget}); operator must decide whether to open a new drawing or raise amend_budget"; evs = (_blocked_task_event(drw, eff_tid, BLOCK_AMEND_BUDGET, msg, f"operator decision required for {drw}: open a new drawing or sign operator.override to raise amend_budget", f"keep {tk} blocked ({BLOCK_AMEND_BUDGET}) awaiting operator decision", at=at_iso),) if (eff_tid and blk is None) else ()
            return None, _gate_dec(False, True, tk, msg, at_iso, in_hash, budget, cts, bkeys, err=AMEND_OUT_OF_SCOPE, kind="business_reject", bcode=BLOCK_AMEND_BUDGET, auto=bool(evs), evs=evs, wake=_build_block_wake(tk, BLOCK_AMEND_BUDGET, msg, bkeys, (), at_iso), level="warn", ops_ev="supervisor.convergence.blocked")
        if blk is not None and actor_role != "operator" and action != "escalate_human": msg = f"{tk} is blocked ({blk.blocked_code}); automated amend action {action!r} forbidden until task.unblocked"; return None, _gate_dec(False, True, tk, msg, at_iso, in_hash, budget, cts, bkeys, err=AMEND_OUT_OF_SCOPE, kind="business_reject", bcode=blk.blocked_code, wake=_build_block_wake(tk, blk.blocked_code, msg, bkeys, (), at_iso), level="warn", ops_ev="supervisor.convergence.rejected")
        if st is not None and st.tripped and cts[2] >= 1 and actor_role != "operator" and action != "escalate_human" and eff_tid is not None:
            all_keys = tuple(sorted(set(bkeys) | set(st.failed_round_keys))); msg = f"{tk} reached cumulative K={cts[1]} again after {cts[2]} intervention(s); must auto-block instead of {action!r}"; ev = _blocked_task_event(drw, eff_tid, BLOCK_CONFIRM_REQUIRED, msg, f"operator decision required on {tk} after repeated post-intervention non-convergence", f"keep {tk} blocked ({BLOCK_CONFIRM_REQUIRED}) pending human decision", at=at_iso)
            return None, _gate_dec(False, True, tk, msg, at_iso, in_hash, budget, cts, all_keys, err=AMEND_OUT_OF_SCOPE, kind="business_reject", bcode=BLOCK_CONFIRM_REQUIRED, auto=True, evs=(ev,), wake=_build_block_wake(tk, BLOCK_CONFIRM_REQUIRED, msg, all_keys, (), at_iso), level="warn", ops_ev="supervisor.convergence.blocked")
        plan = self.ladder.plan_amend_action(action, events=ordered, now=moment, drawing_id=drw, reason=clean_reason, task_id=tid, **kwargs); return plan, _gate_dec(True, False, tk, f"amend_planned:{action}", at_iso, in_hash, budget, cts, bkeys, evs=plan.planned_events)
    def evaluate_authority(self, request: supervisor_authority.AuthorityRequest, *, events: Sequence[Mapping[str, Any]], now: datetime, evidence: Sequence[supervisor_authority.EvidenceRef | Mapping[str, Any]] = (), ledger_segment: str = "current.jsonl", verdict: str | None = None, proposal_id: str | None = None, proposal_decision: str | None = None, capability_ref: str | None = None, idempotency_key: str | None = None, envelopes: Sequence[bytes | bytearray | Mapping[str, Any]] = (), k: int | None = None) -> tuple[supervisor_authority.AdjudicationRecord, GateDecision]:
        sa, moment, rec = supervisor_authority, _check_aware(now), None; snap, ordered, active_blocks, blocked_rounds = _fold_full(events, now=moment, envelopes=envelopes, k=k) if isinstance(request, sa.AuthorityRequest) else (None, [], {}, {})
        drw, tid, bkeys, cts, st = None, None, (), (0, DEFAULT_CONVERGENCE_K if snap is None else snap.default_k, 0), None
        if snap is not None and isinstance(request, sa.AuthorityRequest) and request.action == sa.ACTION_REPAIR_AMEND and request.actor_role != "operator":
            pol_dec = self.policy.evaluate(request, events=events, now=moment); drw, tid = sa._resolve_task_scope(pol_dec.target, sa._opt_line(request.drawing_id, "/request/drawing_id"), sa._opt_line(request.task_id, "/request/task_id")); drw = drw or (_s(request.base_drawing, "drawing_id") if isinstance(request.base_drawing, Mapping) else None)
            active_task = _active_selected_task(ordered, drw, None) if drw and _DRAWING_RE.fullmatch(drw) else None; eff_tid = tid or (_split_task_key(active_task)[1] if active_task else None); tk = f"{drw}/{eff_tid}" if (drw and eff_tid) else None; blk, bkeys, st = (active_blocks.get(tk), tuple(sorted(blocked_rounds.get(tk, ()))), snap.tasks.get(tk)) if tk else (None, (), None); cts = (0, snap.default_k, 0) if st is None else (st.non_convergent_count, st.threshold_k, st.intervention_count)
            if pol_dec.allowed and tk is not None and drw is not None and eff_tid is not None and (blk is not None or (st is not None and st.tripped and cts[2] >= 1)): bkeys = tuple(sorted(set(bkeys) | (set(st.failed_round_keys) if (blk is None and st is not None) else set()))); rec = _block_authority_record(request, pol_dec, ordered, evidence=evidence, ledger_segment=ledger_segment, drw=drw, tid=eff_tid, bcode=blk.blocked_code if blk is not None else BLOCK_CONFIRM_REQUIRED, detail=(f"{tk} is blocked ({blk.blocked_code}); repair_amend forbidden until legal task.unblocked" if blk is not None else f"{tk} reached cumulative non-convergence K={cts[1]} again after {cts[2]} intervention(s); repair_amend auto-blocks task"), violations=((f"active_block:{blk.blocked_code}",) if blk is not None else (f"post_intervention_non_convergence:{cts[0]}/{cts[1]}",)), add_blocked_ev=(blk is None), idempotency_key=idempotency_key)
        if rec is None:
            rec = self.recorder.plan(request, events=events, now=now, evidence=evidence, ledger_segment=ledger_segment, verdict=verdict, proposal_id=proposal_id, proposal_decision=proposal_decision, capability_ref=capability_ref, idempotency_key=idempotency_key); drw, tid = sa._resolve_task_scope(rec.decision.target, sa._opt_line(request.drawing_id, "/request/drawing_id"), sa._opt_line(request.task_id, "/request/task_id")); drw = drw or (_s(request.base_drawing, "drawing_id") if isinstance(request.base_drawing, Mapping) else None); tk = f"{drw}/{tid}" if (drw and tid) else None; st = snap.tasks.get(tk) if (snap is not None and tk) else None; bkeys = tuple(sorted(blocked_rounds.get(tk, ()))) if tk else (); cts = (0, snap.default_k if snap is not None else DEFAULT_CONVERGENCE_K, 0) if st is None else (st.non_convergent_count, st.threshold_k, st.intervention_count)
        cdec = self.evaluate_task(events, target=tk, now=moment, envelopes=envelopes, dispatch_id=(attempt.request["payload"]["dispatch_id"] if (attempt := supervisor_resume.terminal_attempt(events, tk)) else None), k=k) if request.action == supervisor_resume.ACTION and proposal_decision in supervisor_resume.APPROVALS and rec.allowed and tk is not None and drw is not None and tid is not None else None
        if cdec is not None and not cdec.allowed: rec = _block_authority_record(request, rec.decision, ordered, evidence=evidence, ledger_segment=ledger_segment, drw=drw, tid=tid, bcode=cdec.blocked_code, detail=cdec.reason, violations=("non_convergence",), add_blocked_ev=cdec.auto_blocked, idempotency_key=idempotency_key, attempted_type="proposal.decided", error_code=cdec.error_code or AMEND_OUT_OF_SCOPE); return rec, cdec
        budget = _budget_from_ordered(ordered, drw) if drw and _DRAWING_RE.fullmatch(drw) else AmendBudgetState("DRW-0000", 0, DEFAULT_AMEND_BUDGET, False, ()); bcode, err_code, evs, allowed, g_reason = rec.decision.blocked_code, rec.decision.error_code, rec.ledger_events, rec.allowed, rec.decision.reason; stop = (not allowed) and (bcode is not None); is_cb = rec.decision.zone == "convergence_block"; wake = _build_block_wake(rec.decision.target, bcode, g_reason, bkeys if is_cb else (), (st.wake_packet or {}).get("evidence", ()) if (is_cb and st is not None and st.tripped) else (), rec.decision.at) if stop else None
        return rec, _gate_dec(allowed, stop, rec.decision.target, g_reason, moment.isoformat(), rec.input_hash, budget, cts, bkeys, err=err_code, kind=rec.decision.error_kind if not allowed else None, bcode=bcode, auto=bool(bcode and any(e.event_type == "task.blocked" for e in evs)), evs=evs, wake=wake, level=rec.ops_level if allowed else "warn", ops_ev="supervisor.convergence.blocked" if stop else rec.ops_event)
    def evaluate_judge_action(self, judge: supervisor_judge.SupervisorJudge, context: supervisor_judge.JudgeContext, *, events: Sequence[Mapping[str, Any]], now: datetime, envelopes: Sequence[bytes | bytearray | Mapping[str, Any]] = (), dispatch_id: str | None = None, k: int | None = None) -> tuple[supervisor_judge.JudgeAction | None, GateDecision]:
        moment = _check_aware(now); supervisor_judge.validate_judge_instance(judge); action = supervisor_judge.validate_judge_action(judge.decide(context)); ordered, _ = _partition_events(events, now=moment)
        target = context.current_task or (action.target if action is not None else ""); group_sig = _format_group_sig(_group_parts(action.payload, fallback_group_id=_s(action.payload, "group"))) if action is not None and action.kind == "select_channel" else None
        dec = self.evaluate_task(events, target=target, now=moment, envelopes=envelopes, dispatch_id=dispatch_id, group_signature=group_sig, allow_group_switch=(action is not None and action.kind == "select_channel"), k=k)
        if dec.blocked_code is not None or dec.error_code == AMEND_OUT_OF_SCOPE: raise ConvergenceError(AMEND_OUT_OF_SCOPE, f"/task/{dec.target}", dec.reason, "business_reject", wake_packet=dec.wake_packet)
        if action is not None:
            _check_judge_scope(action, target); auth_dec = self.policy.evaluate_judge_action(action, events=ordered, now=moment, context=context)
            if not auth_dec.allowed: raise ConvergenceError(AMEND_OUT_OF_SCOPE if auth_dec.blocked_code else (auth_dec.error_code or WAKE_INVALID), f"/task/{target}", auth_dec.reason, auth_dec.error_kind or "business_reject", wake_packet=_build_block_wake(target, auth_dec.blocked_code, auth_dec.reason, (), (), moment.isoformat()) if auth_dec.blocked_code else None)
            if not dec.allowed and action.kind != "select_channel" and dec.error_code == WAKE_INVALID: return action, GateDecision(True, False, dec.target, f"judge_intervention:{action.kind}", dec.at, dec.input_hash, None, None, None, False, dec.used_amends, dec.amend_budget, dec.non_convergent_count, dec.threshold_k, dec.intervention_count, dec.blocked_round_keys, (), None, "info", "supervisor.convergence.checked")
        if not dec.allowed: raise ConvergenceError(dec.error_code or WAKE_INVALID, f"/task/{dec.target}", dec.reason, dec.error_kind or "business_reject", wake_packet=dec.wake_packet)
        return action, dec
