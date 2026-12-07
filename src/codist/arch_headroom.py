"""Injected configuration, size headroom and allocation replay (REQ-184)."""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from typing import Any

from . import arch_review, ledger_core, ledger_time_view
from .arch_review import LINE_LIMIT, HeadroomError as HeadroomError
from .arch_review import valid_baseline_row as valid_baseline_row
from .grant import GRANT_REVOKED, project_grants
from .ledger_core import GRANT_RECORDED, RATCHET_ALLOCATED, first_ratchet_allocation, ratchet_approval_error, ratchet_grant_scope
from .ledger_shapes import RATCHET_ARCH as ARCH_ID, RATCHET_MEASURED_FROM, ratchet_allowed_to as allowed_to


_check_limit: ContextVar[int | None] = ContextVar("arch_check_line_limit", default=None)


@contextmanager
def check_line_limit(limit: int) -> Iterator[None]:
    """Pass the CLI limit to per-file replay within the shared ARCH check."""
    token = _check_limit.set(limit)
    try:
        yield
    finally:
        _check_limit.reset(token)


def resolve_limit(section: Mapping[str, Any] | None = None, *, non_exempt_max: int = 0) -> int:
    """Resolve the injected arch section; only an explicit limit is subject to the stock floor."""
    return LINE_LIMIT if section is None else validate_arch_section(section, non_exempt_max=non_exempt_max)


def validate_arch_section(section: Mapping[str, Any], *, non_exempt_max: int = 0) -> int:
    return arch_review.resolve_line_limit(section, non_exempt_max=non_exempt_max)


def _positive_limit(limit: int) -> None:
    if type(limit) is not int or limit <= 0:
        raise HeadroomError("line limit must be a positive integer", fix="resolve arch.line_limit before using it")


def ceiling(limit: int, current: int, *, granted: int | None = None) -> int:
    """Add the allowed growth to the greater of measured size and line limit."""
    _positive_limit(limit)
    if type(current) is not int or current < 0:
        raise HeadroomError("current size must be a nonnegative integer", fix="supply measured source lines")
    default = allowed_to(current, limit)
    if granted is None:
        return default
    maximum = allowed_to(current, limit, single_grant=True)
    if type(granted) is not int or not 0 <= granted <= maximum:
        raise HeadroomError(f"single-grant ceiling must be an integer between 0 and {maximum}",
                            fix=f"reduce the granted ceiling to {maximum} or less")
    return max(default, granted)


def headroom(limit: int, current: int, to: int | None = None, *, granted: int | None = None) -> int:
    """Return remaining lines at current size or after an explicitly requested target."""
    cap = ceiling(limit, current, granted=granted)
    if to is None:
        return cap - current
    if type(to) is not int or not current <= to <= cap:
        raise HeadroomError(f"requested size must be between {current} and the ceiling {cap}",
                            fix="reduce the requested size or seek a single grant for at most arch.line_limit extra lines")
    return cap - to


def grandfathered(baseline_rows: Mapping[str, Any], limit: int) -> set[str]:
    """Exclude registered historical rows regardless of the runtime line limit."""
    _positive_limit(limit)
    return {path for path, row in baseline_rows.items() if valid_baseline_row(row)}


def validate_provisional_layer(module: str, layer: str, *, layers: Collection[str],
                               module_layers: Mapping[str, str]) -> None:
    """A provisional mapping may put a new module in a layer already present in the registered ARCH."""
    issues = ledger_core.provisional_layer_violations(module, layer, layers=layers, module_layers=module_layers)
    if not issues:
        return
    if issues[0] == ledger_core.ProvisionalLayerViolation.UNKNOWN_LAYER:
        raise HeadroomError(f"unknown layer {layer!r}", fix="select a layer in the registered ARCH")
    raise HeadroomError(f"module {module!r} already has a registered layer",
                        fix="keep the registered mapping or change it through ARCH registration")


def _closed_milestones(events: list[dict[str, Any]], now: datetime) -> set[str]:
    return {event["payload"]["milestone_id"] for event in events if event["type"] == "milestone.closed"
            and ledger_time_view.is_at_or_before(event["at"], now)}


def _active_scope(grant: dict | None, allocation: dict, revoked: dict[str, dict], now: datetime,
                  closed: set[str]) -> dict | None:
    if (grant is None or (scope := ratchet_grant_scope(grant, allocation)) is None
            or scope.get("milestone") in closed):
        return None
    if ledger_time_view.is_unexpired(grant["payload"]["expires_at"], at=now) and str(grant["seq"]) not in revoked:
        return scope
    return None


def _within_cap(allocation: dict, scope: dict, limit: int, measured: int | None,
                over_limit: list[str] | None = None) -> bool:
    start, target = allocation["from"], allocation["to"]
    approved_limit = allocation.get("limit", limit)
    _positive_limit(approved_limit)
    _positive_limit(limit)
    if type(start) is not int or start < 0 or type(target) is not int or target <= start:
        return False
    observed = start if measured is None else measured
    if type(observed) is not int or observed < 0:
        return False
    cap = allowed_to(min(start, observed), min(approved_limit, limit),
                     single_grant=isinstance(scope.get("single_grant"), dict))
    if target > cap and over_limit is not None and not over_limit:
        over_limit.append(f"from={start}, to={target}, allowed_to={cap}")
    return start <= observed and target <= cap


def _allocation_payload(payload: dict) -> dict:
    return {key: value for key, value in payload.items() if key != RATCHET_MEASURED_FROM}


def allocation_valid(events: list[dict[str, Any]], allocation: dict[str, Any], now: datetime, *,
                     limit: int = LINE_LIMIT, measured: int | None = None) -> bool:
    """Check a payload against its grant, milestone and approval ceiling."""
    if not isinstance(allocation, dict) or not {"grant_seq", "file", "from", "to"} <= allocation.keys():
        return False
    grant_seq = allocation["grant_seq"]
    try:
        if isinstance(grant_seq, str) and grant_seq.isascii() and grant_seq.isdecimal():
            grant_seq = int(grant_seq)
        if type(grant_seq) is not int or grant_seq <= 0:
            return False
        recorded, revoked, _ = project_grants(events, now)
        grant = recorded.get(str(grant_seq))
        scope = _active_scope(grant, allocation, revoked, now, _closed_milestones(events, now))
        if scope is None:
            return False
        if isinstance(scope.get("single_grant"), dict):
            first = first_ratchet_allocation(events, grant)
            if first is not None and _allocation_payload(first["payload"]) != (
                _allocation_payload(allocation) | {"grant_seq": grant_seq}
            ):
                return False
        return _within_cap(allocation, scope, limit, measured)
    except (KeyError, TypeError, ValueError):
        return False


def allocation_event_groups(events: list[dict[str, Any]]) -> tuple[list[dict], dict[str, list[dict]]]:
    """Split shared grant history from allocation candidates scoped to a source file."""
    shared, by_file = [], {}
    for event in events:
        if event["type"] == RATCHET_ALLOCATED:
            by_file.setdefault(event["payload"]["file"], []).append(event)
        elif event["type"] in {GRANT_RECORDED, GRANT_REVOKED, "milestone.closed"}:
            shared.append(event)
    return shared, by_file


def pick_allocation(events: list[dict[str, Any]], file: str, now: datetime, *, limit: int = LINE_LIMIT,
                    measured: int | None = None, anchor: int | None = None,
                    over_limit: list[str] | None = None) -> dict[str, Any] | None:
    """Select the latest valid allocation; optionally collect skipped over-cap diagnostics."""
    check_limit = _check_limit.get() if anchor is not None else None
    if check_limit is not None:
        limit = check_limit
    candidates = [event for event in events if event["type"] == RATCHET_ALLOCATED
                  and event["payload"]["file"] == file]
    if not candidates:
        return None
    try:
        recorded, revoked, _ = project_grants(events, now)
        closed = _closed_milestones(events, now)
    except (KeyError, TypeError, ValueError):
        return None
    for event in sorted(candidates, key=lambda entry: entry["seq"], reverse=True):
        payload = event["payload"]
        try:
            at = datetime.fromisoformat(event["at"])
            grant = recorded.get(str(payload["grant_seq"]))
            if not ledger_time_view.is_at_or_before(at, now) or grant is None:
                continue
            scope = _active_scope(grant, payload, revoked, now, closed)
            if scope is None or (anchor is not None and payload["from"] > anchor):
                continue
            if not _within_cap(payload, scope, limit, measured, over_limit) or ratchet_approval_error(event, grant):
                continue
            if (isinstance(scope.get("single_grant"), dict)
                    and first_ratchet_allocation(events, grant) is not event):
                continue
            return _allocation_payload(payload)
        except (KeyError, TypeError, ValueError):
            continue
    return None


allocation_for = pick_allocation
