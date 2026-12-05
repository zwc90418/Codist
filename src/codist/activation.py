"""Drawing revision activation for manual dispatch and supervisor ticks."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import datetime
from pathlib import Path

from . import clock
from .ledger_core import DRAWING_ACTIVATED, DRAWING_ACTIVATION_ID, CapabilityError, allowed_roles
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


def _find(store: Ledger, drawing_id: str | None, revision: int | None) -> dict | None:
    if not isinstance(drawing_id, str) or type(revision) is not int:
        return None
    events = store.verified_events()
    if not _is_registered(events, drawing_id, revision):
        return None
    return _find_activation(events, drawing_id, revision)


def is_active(root: str | Path, drawing_id: str | None, revision: int | None) -> bool:
    return _find(Ledger(root), drawing_id, revision) is not None


def require_active(
    root: str | Path, drawing_id: str | None, revision: int | None, *, mode: str = "dispatch",
) -> dict | None:
    if mode == "dry_run":
        return None
    event = _find(Ledger(root), drawing_id, revision)
    if event is None:
        raise ActivationError("E_DRAWING_NOT_ACTIVE", f"drawing {drawing_id!r} revision {revision!r} is not active")
    return event


def activate(
    root: str | Path, drawing_id: str, revision: int, *, actor: dict[str, str], at: str,
    ledger: Ledger | None = None, now: Callable[[], datetime] | None = None,
) -> dict:
    """Record activation for a registered revision selected by the supervisor."""
    if drawing_id is None or drawing_id == "" or revision is None or at is None or at == "":
        raise ActivationError("E_FIELD_MISSING", "drawing_id, revision and at are required")
    if not isinstance(drawing_id, str) or DRAWING_ACTIVATION_ID.fullmatch(drawing_id) is None:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", "drawing_id must match DRW-<digits>")
    if type(revision) is not int or revision < 1:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", "revision must be a positive integer")
    try:
        timestamp = datetime.fromisoformat(at)
    except (TypeError, ValueError) as exc:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", "at must be ISO-8601 with a time zone") from exc
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", "at must be ISO-8601 with a time zone")
    current = clock.utc_now() if now is None else now()
    try:
        beyond = timestamp - current > FUTURE_AT_TOLERANCE
    except OverflowError:
        beyond = True
    if beyond:
        raise ActivationError("E_FIELD_OUT_OF_RANGE", f"at exceeds future tolerance ({FUTURE_AT_TOLERANCE.total_seconds():g}s)")
    store = ledger if ledger is not None else Ledger(root)
    obj = {"kind": "drawing", "id": drawing_id}
    payload = {"drawing": {"id": drawing_id, "rev": revision}}
    try:
        if actor.get("role") not in allowed_roles(DRAWING_ACTIVATED):
            return store.append(DRAWING_ACTIVATED, actor, obj, payload, at=at)
        with store.locked():
            events = store.verified_events()
            if not _is_registered(events, drawing_id, revision):
                raise ActivationError("E_DRAWING_NOT_ACTIVE", f"drawing {drawing_id!r} revision {revision!r} is not registered")
            existing = _find_activation(events, drawing_id, revision)
            if existing is not None:
                return existing
            return store.append(DRAWING_ACTIVATED, actor, obj, payload, at=at, locked=True)
    except CapabilityError as exc:
        raise ActivationError(exc.code, exc.detail) from exc
