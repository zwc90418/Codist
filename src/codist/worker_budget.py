"""Pure wall-clock budget and stall timeout predicates for worker runs."""
from __future__ import annotations

from datetime import datetime, timedelta

from . import ledger_time_view


def _exceeded(timestamp: str, seconds: int, *, now: datetime) -> bool:
    if not ledger_time_view.aware(now):
        raise ValueError("now must be a timezone-aware datetime")
    if not isinstance(timestamp, str):
        raise ValueError("timestamp must be an ISO-8601 string")
    if ledger_time_view.parse_at(timestamp) is None:
        raise ValueError("timestamp must include timezone information")
    if type(seconds) is not int or seconds < 0:
        raise ValueError("timeout must be a non-negative integer")
    return ledger_time_view.elapsed_at_least(timestamp, at=now, duration=timedelta(seconds=seconds))


def budget_exceeded(started_at: str, limit_s: int, *, now: datetime) -> bool:
    """Return True when elapsed time since ``started_at`` is at least ``limit_s``."""
    return _exceeded(started_at, limit_s, now=now)


def stall_exceeded(last_activity: str, stall_timeout_s: int, *, now: datetime) -> bool:
    """Return True when silence since ``last_activity`` is at least ``stall_timeout_s``."""
    return _exceeded(last_activity, stall_timeout_s, now=now)
