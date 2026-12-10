"""Central ledger write transaction session, entrypoint registry, and commit permits."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import AbstractContextManager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from types import MappingProxyType
from typing import Any, Iterator, Protocol, Sequence

from . import flow_model, ledger_core, ledger_time_view
from .ledger_codes import CapabilityError, LedgerError, validate_append_at
from .ledger_time_view import SuffixPolicy, WriteOutcome, WritePlan, WriteStatus, WriteView

@dataclass(frozen=True)
class EntrypointSpec:
    entrypoint_id: str
    policy: SuffixPolicy
    event_types: frozenset[str]
    allowed_roles: frozenset[str]
    seal_legacy_append: bool = True
    clock_gate: bool = False
    validate_legacy_at: bool = False
    allow_planned_at: bool = False
    applicable_scenarios: frozenset[str] = frozenset(
        {"rollback", "historical_barrier", "same_cutoff_reentry", "concurrent_head_advance"}
    )

def _spec(
    entrypoint_id: str,
    event_type: str,
    *,
    policy: SuffixPolicy = SuffixPolicy.IDEMPOTENT_RETURN,
    seal_legacy_append: bool = True, clock_gate: bool = False, validate_legacy_at: bool = False, allow_planned_at: bool = False,
) -> tuple[str, EntrypointSpec]:
    return entrypoint_id, EntrypointSpec(
        entrypoint_id=entrypoint_id,
        policy=policy,
        event_types=frozenset({event_type}),
        allowed_roles=ledger_core.allowed_roles(event_type),
        seal_legacy_append=seal_legacy_append, clock_gate=clock_gate, validate_legacy_at=validate_legacy_at, allow_planned_at=allow_planned_at,
    )

ENTRYPOINT_REGISTRY: Mapping[str, EntrypointSpec] = MappingProxyType(dict((
    _spec("grant.revoke", "grant.revoked"),
    _spec("prd.register", "prd.registered"),
    _spec("prd.resign", "prd.resigned"),
    _spec("arch.register", "arch.registered"),
    _spec("milestones.confirm", "milestones.confirmed"),
    _spec("drawing.register", "drawing.validated"),
    _spec("drawing.activate", "drawing.activated", seal_legacy_append=False, validate_legacy_at=True, allow_planned_at=True),
    _spec("ledger.record_grant", "grant.recorded", policy=SuffixPolicy.AUDIT_APPEND_ONLY, seal_legacy_append=False),
    _spec("drawing.record_evidence_waiver", "evidence.waived", seal_legacy_append=False, clock_gate=True),
    _spec("ledger.record_waiver", "review.waived"),
)))

MIGRATED_EVENT_TYPES: frozenset[str] = frozenset().union(*(spec.event_types for spec in ENTRYPOINT_REGISTRY.values() if spec.seal_legacy_append))
@dataclass(frozen=True)
class _CommitPermit:
    ledger_id: int
    entrypoint_id: str
    event_type: str
    actor_role: str
    actor_id: str

_active_tx_permit: ContextVar[_CommitPermit | None] = ContextVar("ledger_write_tx_permit", default=None)

def has_commit_permit(ledger: object, event_type: str, actor: Mapping[str, str]) -> bool:
    permit = _active_tx_permit.get()
    return (
        permit is not None
        and permit.ledger_id == id(ledger)
        and permit.event_type == event_type
        and permit.actor_role == actor.get("role")
        and permit.actor_id == actor.get("id", "")
    )

class _LedgerPort(Protocol):
    def locked(self) -> AbstractContextManager[None]: ...
    def _write_history(self) -> list[dict[str, Any]]: ...
    def _effective_stamp(self, history: list[dict[str, Any]]) -> tuple[datetime, str]: ...
    _write: Any

def resolve_entrypoint(entrypoint_id: str, policy: SuffixPolicy | None = None) -> EntrypointSpec:
    spec = ENTRYPOINT_REGISTRY.get(entrypoint_id)
    if spec is None:
        raise CapabilityError(f"未登记的写事务入口：{entrypoint_id}", path="/write_tx")
    if policy is not None and policy != spec.policy:
        raise CapabilityError(
            f"{entrypoint_id} 绑定策略 {spec.policy.kind}，禁止调用方自选 {policy.kind}",
            path="/write_tx",
        )
    return spec

class WriteTxSession:
    """Single-lock write orchestrator separating visible business view from physical suffix."""

    def __init__(
        self,
        ledger: _LedgerPort,
        *,
        entrypoint_id: str | None,
        policy: SuffixPolicy | None = None,
        explicit_at: str | None = None,
        expected_head: str | None = None,
        planned_at: str | None = None,
        decide: Callable[[WriteView], WritePlan] | None = None,
        read_clock: Callable[[], datetime],
        commit_raw: Callable[..., dict[str, Any]],
        record_denial: Callable[[str, dict[str, str], dict[str, Any], str], None],
        format_stamp: Callable[[datetime], str] = ledger_time_view.format_effective_at,
    ) -> None:
        self._ledger = ledger
        self.spec: EntrypointSpec | None = resolve_entrypoint(entrypoint_id, policy) if entrypoint_id is not None else None
        self.entrypoint_id = self.spec.entrypoint_id if self.spec is not None else ""
        self._policy_arg = policy
        self._explicit_at = explicit_at; self._planned_at = planned_at
        self.expected_head = expected_head
        self._decide = decide
        self._read_clock = read_clock
        self._commit_raw = commit_raw
        self._record_denial = record_denial
        self._format_stamp = format_stamp
        self._clock_gate = self.spec.clock_gate if self.spec is not None else False
        self._lock_cm: AbstractContextManager[None] | None = None
        self._physical: list[dict[str, Any]] | None = None
        self._foundation_seq: int | None = None
        self._gate_at: datetime | None = None
        self._stamp_at: str | None = None
        self._cas_outcome: WriteOutcome | None = None
        self.observed_head: str | None = None
        self.view: WriteView | None = None
        self.outcomes: list[WriteOutcome] = []
        self.outcome: WriteOutcome | None = None

    def __enter__(self) -> WriteTxSession:
        validate_append_at(self._explicit_at); validate_append_at(self._planned_at)
        if self._planned_at is not None and (self.spec is None or not self.spec.allow_planned_at): raise CapabilityError(f"{self.entrypoint_id} 不允许 planned_at", path="/write_tx")
        lock_cm = self._ledger.locked()
        lock_cm.__enter__()
        self._lock_cm = lock_cm
        try:
            physical = self._ledger._write_history()
            foundation_seq = ledger_time_view.foundation_activated_seq(physical)
            if self._explicit_at is not None and foundation_seq is not None:
                raise LedgerError(
                    "explicit event at is forbidden after DRW-0064 activation",
                    code=flow_model.FIELD_OUT_OF_RANGE,
                )
            observed_head = physical[-1]["hash"] if physical else ledger_core.ZERO_HASH
            self._physical = physical
            self._foundation_seq = foundation_seq
            self.observed_head = observed_head
            if (self.spec is None or self.spec.policy.enforce_cas) and self.expected_head is not None and self.expected_head != observed_head:
                self._cas_outcome = self._record_outcome(WriteOutcome(
                    status=WriteStatus.CONFLICT, entrypoint_id=self.entrypoint_id,
                    gate_at=None, stamp_at=None, expected_head=self.expected_head,
                    observed_head=observed_head, committed_head=observed_head,
                    error_code="E_HEAD_MISMATCH", error_detail="ledger predecessor changed",
                ))
                return self

            if foundation_seq is not None:
                gate_at, stamp_at = self._ledger._effective_stamp(physical)
                validation_at = gate_at
            elif self._explicit_at is not None and not self._clock_gate:
                gate_at, stamp_at = ledger_time_view.parse_legacy_stamp(self._explicit_at)
                validation_at = self._read_clock() if self.spec is not None and self.spec.validate_legacy_at else gate_at
            else:
                moment = self._read_clock()
                gate_at = moment
                stamp_at = self._explicit_at if self._explicit_at is not None else (self._planned_at if self._planned_at is not None else self._format_stamp(moment))
                self._ledger._write.commit_at = self._format_stamp(gate_at)
                validation_at = gate_at

            self._gate_at = gate_at
            self._stamp_at = stamp_at
            self.view = ledger_time_view.build_write_view(
                physical,
                gate_at=gate_at,
                stamp_at=stamp_at,
                foundation_seq=foundation_seq,
                validation_at=validation_at,
            )
            if self._decide is not None:
                self.apply(self._decide)
            return self
        except BaseException:
            self._lock_cm = None
            lock_cm.__exit__(None, None, None)
            raise

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        lock_cm = self._lock_cm
        self._lock_cm = None
        if lock_cm is not None:
            lock_cm.__exit__(exc_type, exc, tb)

    def _outcome(self, status: WriteStatus, expected: str | None, **extra: Any) -> WriteOutcome:
        return self._record_outcome(WriteOutcome(
            status=status,
            entrypoint_id=self.entrypoint_id,
            gate_at=self._gate_at,
            stamp_at=extra.pop("stamp_at", self._stamp_at),
            expected_head=expected,
            observed_head=extra.pop("observed_head", self.observed_head),
            committed_head=extra.pop("committed_head", self.observed_head),
            **extra,
        ))

    def bind_entrypoint(self, entrypoint_id: str) -> EntrypointSpec:
        spec = resolve_entrypoint(entrypoint_id, self._policy_arg)
        if self.spec is not None and self.spec.entrypoint_id != spec.entrypoint_id:
            raise CapabilityError(f"写事务已绑定 {self.spec.entrypoint_id}，禁止切换至 {entrypoint_id}", path="/write_tx")
        self.spec = spec
        self.entrypoint_id = spec.entrypoint_id
        return spec

    def apply(
        self,
        decide: Callable[[WriteView], WritePlan],
        *,
        step_expected_head: str | None = None,
        entrypoint_id: str | None = None,
    ) -> WriteOutcome:
        if self._lock_cm is None:
            raise LedgerError("WriteTxSession is not active", code="E_LEDGER_BUSY")
        if entrypoint_id is not None:
            self.bind_entrypoint(entrypoint_id)
        if self.spec is None:
            raise CapabilityError("未绑定写事务入口", path="/write_tx")
        if self._cas_outcome is not None:
            return self._cas_outcome
        assert self._physical is not None and self.view is not None
        assert self._gate_at is not None and self._stamp_at is not None and self.observed_head is not None

        expected = self.expected_head if step_expected_head is None and not self.outcomes else step_expected_head
        if self.spec.policy.enforce_cas and step_expected_head is not None and step_expected_head != self.observed_head:
            return self._outcome(
                WriteStatus.CONFLICT, step_expected_head,
                error_code="E_HEAD_MISMATCH", error_detail="ledger predecessor changed",
            )

        plan = decide(self.view)
        if not isinstance(plan, WritePlan):
            raise TypeError("write_tx decide callback must return a WritePlan")
        if plan.action == "reject":
            return self._outcome(
                WriteStatus.REJECTED, expected,
                error_code=plan.error_code, error_detail=plan.error_detail,
            )

        event_type, actor, obj, payload = self._validate_plan(plan)
        decision, matched, reason = ledger_time_view.evaluate_write_gate(
            self._physical, self.view.visible, self.spec.policy, plan,
        )
        if decision == WriteStatus.REPLAYED_VISIBLE:
            return self._outcome(
                WriteStatus.REPLAYED_VISIBLE, expected,
                event=ledger_time_view.freeze_value(matched), post_visible=True,
            )
        if decision == WriteStatus.DEFERRED_HIDDEN:
            return self._outcome(
                WriteStatus.DEFERRED_HIDDEN, expected,
                event=None, post_visible=False, error_detail=reason,
            )
        if decision == WriteStatus.CONFLICT:
            return self._outcome(
                WriteStatus.CONFLICT, expected,
                event=None, post_visible=False, error_detail=reason,
                conflict_seq=matched["seq"] if matched is not None else None,
            )

        prev_head = self.observed_head
        permit = _CommitPermit(
            ledger_id=id(self._ledger),
            entrypoint_id=self.entrypoint_id,
            event_type=event_type,
            actor_role=actor["role"],
            actor_id=actor.get("id", ""),
        )
        token = _active_tx_permit.set(permit)
        try:
            committed = self._commit_raw(
                event_type,
                actor,
                obj,
                payload,
                cause_seq=plan.cause_seq,
                at=None if self._foundation_seq is not None else self._stamp_at,
                expected_head=prev_head,
            )
        finally:
            _active_tx_permit.reset(token)

        self.observed_head = committed["hash"]
        self._foundation_seq = ledger_time_view.foundation_activated_seq(self._physical)
        self.view = ledger_time_view.build_write_view(
            self._physical,
            gate_at=self._gate_at,
            stamp_at=self._stamp_at,
            foundation_seq=self._foundation_seq,
        )
        post_visible = ledger_time_view.is_event_visible(self._physical, committed["seq"], self._gate_at)
        return self._outcome(
            WriteStatus.APPENDED_VISIBLE if post_visible else WriteStatus.APPENDED_HIDDEN,
            expected,
            stamp_at=committed["at"],
            observed_head=prev_head,
            committed_head=committed["hash"],
            event=ledger_time_view.freeze_value(committed),
            post_visible=post_visible,
        )

    def _validate_plan(self, plan: WritePlan) -> tuple[str, dict[str, str], dict[str, Any], dict[str, Any]]:
        event_type = plan.event_type
        actor = ledger_time_view.thaw_value(plan.actor)
        obj = ledger_time_view.thaw_value(plan.obj)
        payload = ledger_time_view.thaw_value(plan.payload)
        if not isinstance(actor, dict):
            raise CapabilityError("write_tx requires a mapping actor", path="/write_tx")
        if not isinstance(obj, dict):
            raise LedgerError("write_tx requires a mapping object")
        if not isinstance(event_type, str) or event_type not in self.spec.event_types or event_type not in ledger_core.EVENT_TYPES:
            self._record_denial(str(event_type), actor, obj, "entrypoint event type not allowed")
            if self._physical:
                self.observed_head = self._physical[-1]["hash"]
            raise CapabilityError(f"{self.entrypoint_id} 不允许写入事件类型：{event_type}", path="/write_tx")
        role = actor.get("role")
        if role not in self.spec.allowed_roles or role not in ledger_core.allowed_roles(event_type):
            self._record_denial(event_type, actor, obj, "role not allowed")
            if self._physical:
                self.observed_head = self._physical[-1]["hash"]
            raise CapabilityError(f"{role} 无权经 {self.entrypoint_id} 产生 {event_type}", path="/write_tx")
        if obj.get("kind") not in ledger_core.OBJECT_KINDS:
            raise LedgerError(f"未登记的 object.kind：{obj.get('kind')}")
        ledger_core.validate_payload(event_type, payload, object_kind=obj["kind"])
        return event_type, actor, obj, payload

    def _record_outcome(self, outcome: WriteOutcome) -> WriteOutcome:
        self.outcome = outcome
        self.outcomes.append(outcome)
        return outcome


def review_fact_plan(
    event_type: str, actor: Mapping[str, str], obj: Mapping[str, Any], payload: Mapping[str, Any],
) -> WritePlan:
    frozen_identity = ledger_time_view.freeze_value(payload["object"])
    frozen_actor = ledger_time_view.freeze_value(dict(actor))
    frozen_obj = ledger_time_view.freeze_value(dict(obj))
    frozen_payload = ledger_time_view.freeze_value(dict(payload))
    return WritePlan(
        action="append",
        event_type=event_type,
        actor=actor,
        obj=obj,
        payload=payload,
        key_match=lambda ev: ev.get("type") == event_type and (ev.get("payload") or {}).get("object") == frozen_identity,
        semantic_match=lambda ev: (
            ev.get("type") == event_type and ev.get("object") == frozen_obj and ev.get("actor") == frozen_actor
            and ev.get("cause_seq") is None and ev.get("payload") == frozen_payload
        ),
        relevant=lambda ev: ev.get("type") == event_type and (ev.get("payload") or {}).get("object") == frozen_identity,
    )


def unwrap_review_fact(outcome: WriteOutcome) -> tuple[dict[str, Any], bool]:
    if outcome.status == WriteStatus.APPENDED_VISIBLE and outcome.event is not None:
        return ledger_time_view.thaw_value(outcome.event), True
    if outcome.status == WriteStatus.REPLAYED_VISIBLE and outcome.event is not None:
        return ledger_time_view.thaw_value(outcome.event), False
    if outcome.status in (WriteStatus.APPENDED_HIDDEN, WriteStatus.DEFERRED_HIDDEN):
        detail = f"{outcome.entrypoint_id} hidden by later ledger time"
        if outcome.event is not None:
            detail += f" (seq={outcome.event['seq']} hash={outcome.event['hash']})"
        raise ledger_core.LedgerBusy(detail)
    raise LedgerError(outcome.error_detail or "review fact conflict", code=outcome.error_code or "E_HEAD_MISMATCH")


_visible_scope: ContextVar[tuple[Path, tuple[dict[str, Any], ...]] | None] = ContextVar("ledger_visible_scope", default=None)


@contextmanager
def visible_read_scope(root: str | Path, events: Sequence[Mapping[str, Any]]) -> Iterator[None]:
    token = _visible_scope.set((Path(root).resolve(), tuple(ledger_time_view.thaw_value(e) for e in events)))
    try:
        yield
    finally:
        _visible_scope.reset(token)


def scoped_visible_events(root: Path) -> list[dict[str, Any]] | None:
    scoped = _visible_scope.get()
    if scoped is not None and root.resolve() == scoped[0]:
        return [ledger_time_view.thaw_value(item) for item in scoped[1]]
    return None
