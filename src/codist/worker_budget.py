"""Pure wall-clock budget and stall timeout predicates for worker runs."""
from __future__ import annotations

from datetime import datetime, timedelta


def _exceeded(timestamp: str, seconds: int, *, now: datetime) -> bool:
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    if not isinstance(timestamp, str):
        raise ValueError("timestamp must be an ISO-8601 string")
    parsed = datetime.fromisoformat(timestamp)
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include timezone information")
    if type(seconds) is not int or seconds < 0:
        raise ValueError("timeout must be a non-negative integer")
    return (now - parsed) >= timedelta(seconds=seconds)


def budget_exceeded(started_at: str, limit_s: int, *, now: datetime) -> bool:
    """Return True when elapsed time since ``started_at`` is at least ``limit_s``."""
    return _exceeded(started_at, limit_s, now=now)


def stall_exceeded(last_activity: str, stall_timeout_s: int, *, now: datetime) -> bool:
    """Return True when silence since ``last_activity`` is at least ``stall_timeout_s``."""
    return _exceeded(last_activity, stall_timeout_s, now=now)
