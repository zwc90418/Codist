"""Drawing revision activation for manual dispatch and supervisor ticks."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from typing import Any

from . import clock, drawing_inputs, drawing_registry, ledger_time_view, next_model, plan_model, supervisor_queue
from .ledger_core import DRAWING_ACTIVATED, DRAWING_ACTIVATION_ID, LedgerBusy, LedgerError, validate_append_at
from .ledger_store import FUTURE_AT_TOLERANCE, Ledger


class ActivationError(RuntimeError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {detail}")


def activation_events(root: str | Path) -> list[dict]:
    return [event for event in Ledger(root).verified_events() if event["type"] == DRAWING_ACTIVATED]


def _find_activation(events: Iterable[dict], drawing_id: str, revision: int) -> dict | None:
    identity = {"id": drawing_id, "rev": revision}
    return next((event for event in events
                 if event["type"] == DRAWING_ACTIVATED and event["payload"]["drawing"] == identity), None)


def _is_registered(events: Iterable[dict], drawing_id: str, revision: int) -> bool:
    return any(
        event["type"] == "drawing.validated"
        and event["payload"]["drawing_id"] == drawing_id
        and event["payload"]["revision"] == revision
        for event in events
    )


def _find(
    store: Ledger | None, drawing_id: str | None, revision: int | None,
    *, events: Iterable[dict] | None = None,
) -> dict | None:
    if not isinstance(drawing_id, str) or type(revision) is not int:
        return None
    history = list(store.verified_events() if events is None else events)
    if not _is_registered(history, drawing_id, revision):
        return None
    return _find_activation(history, drawing_id, revision)


def is_active(root: str | Path, drawing_id: str | None, revision: int | None) -> bool:
    return _find(Ledger(root), drawing_id, revision) is not None


def has_hidden_activation(
    visible: list[dict], physical: Sequence[dict],
    drawing_id: str | None, revision: int | None,
) -> bool:
    if not isinstance(drawing_id, str) or type(revision) is not int:
        return False
    if _find(None, drawing_id, revision, events=visible) is not None:
        return False
    def _matches(row: dict) -> bool:
        p = row.get("payload") or {}
        return (
            (row.get("type") == "drawing.validated" and p.get("drawing_id") == drawing_id and p.get("revision") == revision)
            or (row.get("type") == DRAWING_ACTIVATED and p.get("drawing") == {"id": drawing_id, "rev": revision})
        )
    state, _ = ledger_time_view.classify_suffix(physical, visible, relevant=_matches)
    return state == "conflict" and _find(None, drawing_id, revision, events=physical) is not None


def require_active(
    root: str | Path, drawing_id: str | None, revision: int | None, *, mode: str = "dispatch",
    events: Iterable[dict] | None = None,
) -> dict | None:
    if mode == "dry_run":
        return None
    event = _find(None if events is not None else Ledger(root), drawing_id, revision, events=events)
    if event is None:
        raise ActivationError("E_DRAWING_NOT_ACTIVE", f"drawing {drawing_id!r} revision {revision!r} is not active")
    return event


def _activation_plan(drawing_id: str, revision: int, actor: dict[str, str], obj: dict[str, Any], payload: dict[str, Any]) -> Callable[[ledger_time_view.WriteView], ledger_time_view.WritePlan]:
    identity = ledger_time_view.freeze_value({"id": drawing_id, "rev": revision})

    def same_activation(event: Any) -> bool:
        return event.get("type") == DRAWING_ACTIVATED and (event.get("payload") or {}).get("drawing") == identity

    def decide(view: ledger_time_view.WriteView) -> ledger_time_view.WritePlan:
        if not _is_registered(view.visible, drawing_id, revision):
            return ledger_time_view.WritePlan.reject("E_DRAWING_NOT_ACTIVE", f"drawing {drawing_id!r} revision {revision!r} is not registered")
        return ledger_time_view.WritePlan.append(
            DRAWING_ACTIVATED, actor, obj, payload, key_match=same_activation, semantic_match=same_activation,
            relevant=lambda ev: ev.get("type") == DRAWING_ACTIVATED and ((ev.get("payload") or {}).get("drawing") or {}).get("id") == drawing_id,
        )

    return decide


def _check_legacy_at(at: str | None, now: Callable[[], datetime] | None) -> None:
    if at in (None, ""):
        raise ActivationError("E_FIELD_MISSING", "--at is required before DRW-0064 activation")
    validate_append_at(at)
    current = clock.utc_now() if now is None else now()
    if not ledger_time_view.within_future_tolerance(at, clock_read=current):
        raise ActivationError("E_FIELD_OUT_OF_RANGE", f"at exceeds future tolerance ({FUTURE_AT_TOLERANCE.total_seconds():g}s)")


def activate(
    root: str | Path, drawing_id: str, revision: int, *, actor: dict[str, str], at: str | None = None,
    ledger: Ledger | None = None, now: Callable[[], datetime] | None = None,
    _planned_at: datetime | None = None,
) -> dict:
    """Record activation for a registered revision selected by the supervisor."""
    if drawing_id is None or drawing_id == "" or revision is None:
        raise ActivationError("E_FIELD_MISSING", "drawing_id and revision are required")
    if not isinstance(drawing_id, str) or DRAWING_ACTIVATION_ID.fullmatch(drawing_id) is None:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", "drawing_id must match DRW-<digits>")
    if type(revision) is not int or revision < 1:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", "revision must be a positive integer")
    store = ledger if ledger is not None else Ledger(root, clock_source=now)
    obj = {"kind": "drawing", "id": drawing_id}
    payload = {"drawing": {"id": drawing_id, "rev": revision}}
    try:
        validate_append_at(at)
        if at is not None:
            _check_legacy_at(at, now)
        elif not store.dir.exists():
            _check_legacy_at(_planned_at.isoformat() if _planned_at is not None else None, now)
        if at is None and _planned_at is not None and ledger_time_view.foundation_activated_seq(store.verified_events()) is None:
            at = _planned_at.isoformat()
        with store.write_tx("drawing.activate", explicit_at=at, decide=_activation_plan(drawing_id, revision, actor, obj, payload)) as session:
            outcome = session.outcome
        assert outcome is not None
        if outcome.status in (ledger_time_view.WriteStatus.APPENDED_VISIBLE, ledger_time_view.WriteStatus.REPLAYED_VISIBLE) and outcome.event is not None:
            return ledger_time_view.thaw_value(outcome.event)
        if outcome.status in (ledger_time_view.WriteStatus.APPENDED_HIDDEN, ledger_time_view.WriteStatus.DEFERRED_HIDDEN):
            raise LedgerBusy(outcome.error_detail or "drawing activation hidden by later ledger time")
        raise ActivationError(outcome.error_code or "E_DRAWING_NOT_ACTIVE", outcome.error_detail or "drawing activation rejected")
    except LedgerBusy:
        raise
    except LedgerError as exc:
        raise ActivationError(exc.code, exc.detail) from exc


def registered_contract(root: Path, registration: dict) -> dict:
    drawing_id, revision = registration["drawing_id"], registration["revision"]
    current = drawing_inputs.read_repo_drawing(root, drawing_id, strict_io=True)
    if current is None or current.get("revision") != revision:
        current = drawing_inputs._read_historical_block(root, drawing_id, revision)
    if (current is None or current.get("drawing_id") != drawing_id
            or not drawing_inputs._block_authentic(current, [registration])):
        raise ValueError(f"cannot verify registered drawing {drawing_id} rev{revision}")
    return current


def ready_task_preview(root: Path, events: Sequence[Mapping[str, Any]], pin: supervisor_queue.DrawingPin) -> str | None:
    if (block := drawing_registry._registered_text_block(root, pin.drawing_id, pin.revision, pin.drawing_hash)) is None or not isinstance(block.get("tasks"), list): return None
    ev_list, tasks = list(events), block["tasks"]
    if (act := next((t["task_id"] for t in tasks if plan_model.task_state(ev_list, pin.drawing_id, t["task_id"]) == "active"), None)) is not None: return f"{pin.drawing_id}/{act}"
    try: skips = plan_model.fold_skips(ev_list, pin.drawing_id)
    except plan_model.SkipStateError: skips = {}
    return f"{pin.drawing_id}/{nxt['task_id']}" if (nxt := next_model._ready_task({"drawing": {"id": pin.drawing_id, "tasks": tasks}, "task_states": {t["task_id"]: plan_model.task_state(ev_list, pin.drawing_id, t["task_id"]) for t in tasks}, "accepted_tasks": {ev["object"]["id"] for ev in ev_list if ev.get("type") == "task.accepted" and isinstance(ev.get("object"), Mapping) and isinstance(ev["object"].get("id"), str)}, "skips": skips})) is not None else None
