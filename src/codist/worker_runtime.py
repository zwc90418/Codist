"""Dispatch checks, lifecycle replay, budgets, and worker authority."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from hashlib import sha256
from types import MappingProxyType
from typing import Any, Iterable, Mapping, Sequence, TypedDict

from . import _ledger_recover, ledger_shapes, ledger_time_view, supervisor_reconcile, worker_config, worker_receipt
from .canonical import canonical_bytes
from .ledger_core import (
    DISPATCH_ENDED, DISPATCH_REQUESTED, DISPATCH_STARTED, OBJECT_KINDS, REVIEW_WAIVED, CapabilityError, allowed_roles,
)
from .ledger_store import Ledger
from .next_model import STAGES

_DISPATCH_STAGES = frozenset(STAGES) | {"discussion", "build"}
_THREE_EVENT_PRD_REVISION = 32
_ROUND_LIMITS_S = MappingProxyType({"requirements": 120, "arch": 120, "management": 120, "code": 3600})


class DispatchError(RuntimeError):
    """Dispatch refusal classified as invalid_input, conflict, or io."""

    def __init__(self, kind: str, detail: str) -> None:
        self.kind, self.detail = kind, detail
        super().__init__(f"{kind}: {detail}")


def require_stage(stage: object) -> str:
    if stage is None or (isinstance(stage, str) and not stage.strip()):
        raise DispatchError("invalid_input", "E_DISPATCH_NO_STAGE: stage is required")
    if not isinstance(stage, str):
        raise DispatchError("invalid_input", "E_TYPE_MISMATCH: stage must be a string")
    if stage not in _DISPATCH_STAGES:
        raise DispatchError("invalid_input", f"E_FIELD_OUT_OF_RANGE: unknown stage {stage!r}")
    return stage


def single_artifact(artifacts: object) -> str:
    if not isinstance(artifacts, list):
        raise DispatchError("invalid_input", "E_TYPE_MISMATCH: artifacts must be a list")
    if len(artifacts) != 1:
        raise DispatchError("invalid_input", "E_DISPATCH_MULTI_ARTIFACT: exactly one artifact is required")
    kind = artifacts[0]
    if not isinstance(kind, str) or not kind.strip():
        raise DispatchError("invalid_input", "E_TYPE_MISMATCH: artifact_kind must be a nonempty string")
    return kind


def check_axes(
    worker_type: object,
    artifact_kind: object,
    stage: object,
    expected_stage: object,
    *,
    enforce_write: bool = True,
) -> None:
    declared = require_stage(stage)
    expected = require_stage(expected_stage)
    if not isinstance(worker_type, str) or not worker_type.strip():
        raise DispatchError("invalid_input", "E_TYPE_MISMATCH: worker_type must be a nonempty string")
    kind = single_artifact([artifact_kind])
    if declared != expected:
        raise DispatchError("conflict", f"BLOCK_ROUTE_MISMATCH: stage {declared!r} != {expected!r}")
    if enforce_write:
        try:
            worker_config.write_authority(worker_type, kind)
        except worker_config.WorkerConfigError as exc:
            raise DispatchError("invalid_input", str(exc)) from exc


def require_initiator(ledger: Ledger, actor: dict[str, str], event_type: str, dispatch_id: str) -> None:
    """Use the ledger's role gate and its standard denial audit."""
    if actor.get("role") not in allowed_roles(event_type):
        ledger.append(event_type, actor, {"kind": "dispatch", "id": dispatch_id}, {})


@dataclass(frozen=True, slots=True)
class DispatchEvents:
    requested: dict | None
    started: dict | None
    ended: dict | None


def dispatch_events(events: Iterable[dict], dispatch_id: str) -> DispatchEvents:
    """Read one lifecycle in ledger order, including pre-rev32 pairs without a start."""
    lifecycle: dict[str, dict] = {}
    three_events_required = False
    legacy_request = True
    for event in events:
        event_type = event["type"]
        if event_type == "prd.registered" and event["payload"]["prd_id"] == "PRD-0001":
            three_events_required |= event["payload"]["revision"] >= _THREE_EVENT_PRD_REVISION
        if event_type not in (DISPATCH_REQUESTED, DISPATCH_STARTED, DISPATCH_ENDED):
            continue
        if event["payload"]["dispatch_id"] != dispatch_id:
            continue
        if event["object"] != {"kind": "dispatch", "id": dispatch_id}:
            raise DispatchError("conflict", f"{dispatch_id}: dispatch_id 与 object 不一致")
        if (event_type in lifecycle or DISPATCH_ENDED in lifecycle
                or (event_type != DISPATCH_REQUESTED and DISPATCH_REQUESTED not in lifecycle)):
            raise DispatchError("conflict", f"{dispatch_id}: 重复或倒序的 {event_type}")
        if event_type == DISPATCH_REQUESTED:
            legacy_request = not three_events_required
        if event_type == DISPATCH_ENDED and not legacy_request and DISPATCH_STARTED not in lifecycle:
            raise DispatchError("conflict", f"{dispatch_id}: dispatch.ended 缺同 id 的 dispatch.started")
        lifecycle[event_type] = event
    return DispatchEvents(lifecycle.get(DISPATCH_REQUESTED), lifecycle.get(DISPATCH_STARTED),
                          lifecycle.get(DISPATCH_ENDED))


def pending_adhoc_write(events: Iterable[dict], dispatch_id: str, actor: Mapping[str, str]) -> dict | None:
    """Read a partially recorded write-class adhoc start by its unique lifecycle id."""
    history = [event for event in events if event["type"].startswith("dispatch.")
               and event["payload"].get("dispatch_id") == dispatch_id]
    if len(history) == 1:
        event = history[0]
        payload = event["payload"]
        if (event["type"] == DISPATCH_REQUESTED and event["actor"] == actor
                and payload.get("artifact_kind") and payload["target"].startswith("adhoc/")):
            return event
    return None


def matches_adhoc_start(baseline, requested, payload, authority, allowed, rules, schema) -> bool:
    """Bind the persisted workspace baseline to the still-unstarted request."""
    if not isinstance(baseline, dict) or requested["payload"] != payload:
        return False
    expected = {"schema": schema, "dispatch_id": payload["dispatch_id"], "authority": authority,
                "allowed_explicit": sorted(allowed) if allowed is not None else None, "mod_rules": rules,
                "before_len": requested["seq"] - 1,
                "before_tail_hash": requested["prev_hash"] if requested["seq"] > 1 else ""}
    return all(baseline.get(key) == value for key, value in expected.items())


def audit_adhoc_ledger_append(store: Ledger, after: list[dict[str, Any]] | None, before_len: int, before_tail: str | None, prior_fp: str | None, *, actor: Mapping[str, str], reconcile_did: str | None = None, new_segs: Sequence[str] = ()) -> tuple[bool, set[str]]:
    if after is None or len(after) <= before_len or (before_len > 0 and before_tail is not None and after[before_len - 1].get("hash") != before_tail): return False, set()
    try:
        if not store._read_head() or store.verify() != len(after): return False, set()
        new_evs, ended_before = after[before_len:], {ev["payload"]["dispatch_id"] for ev in after[:before_len] if ev["type"] == DISPATCH_ENDED}; ro_dids = {ev["payload"]["dispatch_id"] for ev in after if ev["type"] == DISPATCH_REQUESTED and (ev["payload"].get("target") or "").startswith("adhoc/") and ev["payload"].get("artifact_kind") is None and ev.get("actor") == actor and ev["payload"]["dispatch_id"] not in ended_before}
        if any(ev["type"] != "capability.denied" and not (reconcile_did and (ev.get("payload") or {}).get("dispatch_id") == reconcile_did and ((ev["type"] in (DISPATCH_REQUESTED, DISPATCH_STARTED) and ev.get("actor") == actor) or (ev["type"] in ("dispatch.reconciled", DISPATCH_ENDED) and (ev.get("actor") or {}).get("role") == "supervisor"))) and (ev["type"] not in (DISPATCH_REQUESTED, DISPATCH_STARTED, DISPATCH_ENDED) or ev["payload"].get("dispatch_id") not in ro_dids) for ev in new_evs): return False, set()
        suffix = b"".join(canonical_bytes(event) + b"\n" for event in new_evs)
        return (True, ro_dids) if _ledger_recover.matches_append_bytes([*(store.dir.parent / p for p in new_segs), store.path], suffix, prior_fp) else (False, set())
    except Exception: return False, set()


def parse_event_at(value: object, name: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise DispatchError("invalid_input", f"{name} 必须是 UTC ISO-8601 字符串")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise DispatchError("invalid_input", f"{name} 不是合法 ISO-8601：{value!r}") from exc
    if parsed.tzinfo is None:
        raise DispatchError("invalid_input", f"{name} 必须带时区：{value!r}")
    return parsed


def dispatch_duration(first: dict, ended: dict, *, anchor: str) -> float:
    if first.get("type") != anchor or ended.get("type") != DISPATCH_ENDED:
        raise DispatchError("invalid_input", f"耗时只能由 {anchor}/{DISPATCH_ENDED} 派生")
    first_payload, end_payload = first.get("payload"), ended.get("payload")
    if not isinstance(first_payload, dict) or not isinstance(end_payload, dict):
        raise DispatchError("invalid_input", "事件 payload 必须是对象")
    dispatch_id = first_payload.get("dispatch_id")
    if not isinstance(dispatch_id, str) or not dispatch_id or dispatch_id != end_payload.get("dispatch_id"):
        raise DispatchError("conflict", "两条事件的 dispatch_id 不一致，不能配对")
    anchor_at = anchor.removeprefix("dispatch.") + ".at"
    end_at = parse_event_at(ended.get("at"), "ended.at")
    start_at = parse_event_at(first.get("at"), anchor_at)
    if ledger_time_view.is_before(end_at, start_at):
        raise DispatchError("invalid_input", f"ended.at 早于 {anchor_at}（时间倒序）")
    return (end_at - start_at).total_seconds()


@dataclass(frozen=True, slots=True)
class RoundBudget:
    duration_s: float
    limit_s: int
    timed_out: bool

    @property
    def duration_minutes(self) -> float:
        return self.duration_s / 60

    @property
    def remaining_minutes(self) -> float:
        return 0.0 if self.timed_out else (self.limit_s - self.duration_s) / 60

    @property
    def exhausted(self) -> bool:
        return self.remaining_minutes == 0.0


def round_limit_s(worker_type: str | None, *, legacy_limit_s: int | None = None) -> int:
    if worker_type is None:
        if type(legacy_limit_s) is not int or legacy_limit_s <= 0:
            raise DispatchError("invalid_input", "单轮预算上限必须是正整数秒")
        return legacy_limit_s
    if worker_type not in _ROUND_LIMITS_S:
        raise DispatchError("invalid_input", f"E_WORKER_TYPE_UNKNOWN: {worker_type!r}")
    return _ROUND_LIMITS_S[worker_type]


def round_budget(
    started: dict | None, ended: dict, *, worker_type: str | None, legacy_limit_s: int | None = None,
) -> RoundBudget:
    """Derive the single-round budget from event timestamps and this round's configured limit."""
    if started is None:
        raise DispatchError("conflict", "dispatch.ended 缺同 id 的 dispatch.started")
    duration_s = dispatch_duration(started, ended, anchor=DISPATCH_STARTED)
    limit_s = round_limit_s(worker_type, legacy_limit_s=legacy_limit_s)
    outcome = ended["payload"].get("outcome")
    if not isinstance(outcome, str) or outcome not in ledger_shapes.DISPATCH_OUTCOMES:
        raise DispatchError("invalid_input", "E_FIELD_OUT_OF_RANGE: outcome 不在闭集内")
    return RoundBudget(duration_s, limit_s, outcome == "timeout" or duration_s > limit_s)



def terminal_submission_evidence(read, events, requested, started, ended):
    """Bind the checked worker evidence to the committed dispatch budget."""
    captured: dict[str, bytes] = {}

    def capture(relative, limit=65536):
        raw = read(relative, limit)
        captured[relative] = raw
        return raw

    path, base, report_path, receipt, report_sha = worker_receipt.terminal_evidence(
        capture, requested, started, ended,
    )
    receipt_raw = captured.get(f"{base}/receipt.json")
    receipt_sha = sha256(receipt_raw).hexdigest() if receipt_raw is not None else None
    foundation = ledger_time_view.foundation_activated_seq(events)
    if foundation is not None and ended["seq"] > foundation:
        worker_receipt.check_receipt(receipt, requested, started)
        runner = requested["payload"]["runner"]
        did = requested["payload"]["dispatch_id"]
        envelope = supervisor_reconcile.parse_done_envelope(
            captured[path], expected_run_id=runner["run_id"], expected_dispatch_id=did,
        )
        reported = receipt["budget"]
        if not ledger_time_view.same_instant(reported["started_at"], started["at"]):
            raise worker_receipt.ReceiptError("E_RECEIPT_TIME_MISMATCH", "budget.started_at")
        if (reported["duration_s"] != envelope["duration_s"]
                or not ledger_time_view.is_at_or_before(reported["ended_at"], ended["at"])):
            raise worker_receipt.ReceiptError("E_RECEIPT_TIME_MISMATCH", "budget.ended_at", "budget.duration_s")
        committed = worker_receipt._event_times(started, ended, dispatch_id=did)
        receipt = receipt | {"at": committed["ended_at"], "budget": committed}
    return path, base, report_path, receipt, report_sha, receipt_sha


_REVIEW_TRIGGER = "review.trigger"
_REVIEW_VERIFY = "review.report.verify"
_CODE_WRITE = "code.write"
_COMMON_WORKER_EVENTS = frozenset({
    "proposal.raised", "note.recorded", "finding.disputed", _REVIEW_TRIGGER, _REVIEW_VERIFY,
})
worker_events = MappingProxyType({
    "requirements": _COMMON_WORKER_EVENTS | {"reqdiscuss.append", "coverage.candidate.write", "prd.draft.write"},
    "arch": _COMMON_WORKER_EVENTS | {"arch.draft.write"},
    "management": _COMMON_WORKER_EVENTS | {"milestones.draft.write", "drawing.draft.write"},
    "code": _COMMON_WORKER_EVENTS | {_CODE_WRITE},
})


class DenialPayload(TypedDict):
    attempted_type: str
    actor_role: str
    actor_id: str
    reason: str


@dataclass(frozen=True, slots=True)
class RoleDecision:
    code: str | None = None
    denial: DenialPayload | None = None

    @property
    def allowed(self) -> bool:
        return self.code is None


class WorkerRequestError(RuntimeError):
    """A worker request whose context does not meet its authority requirements."""

    def __init__(self, code: str, reason: str) -> None:
        self.code = code
        super().__init__(reason)


def _denied(actor: str, event: str, reason: str, *, code: str = "E_CAPABILITY") -> RoleDecision:
    return RoleDecision(code, {
        "attempted_type": event,
        "actor_role": "supervisor" if actor == "supervisor" else "worker",
        "actor_id": actor,
        "reason": reason,
    })


def require_role(
    worker_type: str, event: str, *, target: str | None = None,
    current_task: str | None = None, registered: bool | None = None,
) -> RoleDecision:
    """Decide an event or local worker request by type without writing to the ledger.

    The caller supplies authenticated worker_type, registry status, and current_task
    from the activated drawing for this dispatch. Local requests are not ledger events.
    """
    if not isinstance(worker_type, str) or not worker_type.strip():
        return _denied("unknown", str(event), "worker type is missing or invalid")
    if not isinstance(event, str) or not event.strip():
        return _denied(worker_type, str(event), "event is missing or invalid")
    if event == REVIEW_WAIVED and worker_type == "supervisor" and worker_type in allowed_roles(event):
        return RoleDecision()
    if event not in worker_events.get(worker_type, ()):
        return _denied(worker_type, event, "event is not allowed for this actor type")
    if event == _CODE_WRITE and (
        not isinstance(target, str) or not target.strip() or target != current_task
    ):
        return _denied(worker_type, event, "target is not the active current task", code="E_FIELD_OUT_OF_RANGE")
    if event.endswith(".draft.write") and registered is not False:
        return _denied(worker_type, event, "target is not a confirmed draft")
    return RoleDecision()


def authorize_worker_request(
    ledger: Ledger, worker_type: str, event_type: str, actor: dict[str, str], obj: dict[str, Any],
    *, target: str | None = None, current_task: str | None = None, registered: bool | None = None,
    cause_seq: int | None = None, locked: bool = False, at: str | None = None,
) -> None:
    """Gate a request from an authenticated actor and journal any refusal before raising it."""
    decision = require_role(worker_type, event_type, target=target, current_task=current_task, registered=registered)
    if decision.code is None:
        return
    denial = decision.denial
    assert denial is not None
    kind = obj.get("kind")
    audit_object = {"kind": kind if isinstance(kind, str) and kind in OBJECT_KINDS else "system",
                    "id": str(obj.get("id", "unknown"))}
    ledger.append(
        "capability.denied", {"role": "validator", "id": "codist.worker_runtime"}, audit_object,
        {**denial, "actor_role": str(actor.get("role", "")), "actor_id": str(actor.get("id", ""))},
        cause_seq=cause_seq, locked=locked, at=at,
    )
    reason = denial["reason"]
    if decision.code == "E_CAPABILITY":
        raise CapabilityError(reason)
    raise WorkerRequestError(decision.code, reason)


def append_worker_event(
    ledger: Ledger, worker_type: str, event_type: str, actor: dict[str, str],
    obj: dict[str, Any], payload: dict[str, Any], *, target: str | None = None,
    current_task: str | None = None, registered: bool | None = None,
    cause_seq: int | None = None, locked: bool = False, at: str | None = None,
) -> dict[str, Any]:
    """Append a worker event after applying worker-type authority."""
    authorize_worker_request(
        ledger, worker_type, event_type, actor, obj, target=target, current_task=current_task,
        registered=registered, cause_seq=cause_seq, locked=locked, at=at,
    )
    return ledger.append(event_type, actor, obj, payload, cause_seq=cause_seq, locked=locked, at=at)


def self_review_scope(
    worker_type: str, event: str, *, overrides: object = None,
    receipt: object = None, report_bytes: bytes | None = None, artifact_hash: str | None = None,
) -> RoleDecision:
    """Authorize review requests or verify the sealed report from a trusted T04 receipt.

    The caller resolves review configuration and computes artifact_hash using the
    artifact's canonical content hash. Report integrity uses the raw report bytes.
    """
    decision = require_role(worker_type, event)
    if not decision.allowed:
        return decision
    if event not in (_REVIEW_TRIGGER, _REVIEW_VERIFY, REVIEW_WAIVED):
        return _denied(worker_type, event, "event is outside self-review scope")
    if overrides is not None:
        return _denied(worker_type, event, "review group, model and rubric come from configuration")
    if event != _REVIEW_VERIFY:
        return decision
    try:
        worker_receipt.check_receipt(receipt)
    except worker_receipt.ReceiptError as exc:
        return _denied(worker_type, event, "no valid receipt binding", code=exc.code)
    if receipt["worker_type"] != worker_type:
        return _denied(worker_type, event, "receipt belongs to a different worker type")
    review = receipt["review"]
    if not isinstance(review, dict) or not isinstance(report_bytes, bytes) or artifact_hash is None:
        return _denied(worker_type, event, "completed report and artifact hash are required", code="E_FIELD_MISSING")
    if sha256(report_bytes).hexdigest() != review["report_sha256"]:
        return _denied(worker_type, event, "report bytes do not match receipt review.report_sha256")
    if artifact_hash != receipt["artifact"]["hash"]:
        return _denied(worker_type, event, "artifact content hash changed", code="E_REVIEW_RECORD_STALE")
    return decision
