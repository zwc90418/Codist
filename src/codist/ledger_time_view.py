"""Time rules for verified ledger histories, independent of I/O and clocks."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

FOUNDATION_DRAWING = "DRW-0064"
LEGACY_FUTURE_TOLERANCE = timedelta(seconds=5)


class EventTimeError(ValueError):
    code = "E_FIELD_OUT_OF_RANGE"
    path = "/ledger/at"
    message = "ledger event timestamp must include timezone"

    def __init__(self) -> None:
        super().__init__(self.message)

    def to_dict(self) -> dict[str, object]:
        return {"ok": False, "code": self.code, "path": self.path, "message": self.message, "kind": "input_error"}


def aware(value: object) -> bool:
    return isinstance(value, datetime) and value.utcoffset() is not None


def parse_at(value: object) -> datetime | None:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return None
    return value if aware(value) else None


def require_at(value: object) -> datetime:
    if (instant := parse_at(value)) is None:
        raise ValueError("ledger timestamp must include a time zone offset")
    return instant


def format_utc_ms(value: datetime) -> str:
    return require_at(value).astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def foundation_activated_seq(events: Iterable[Mapping[str, Any]]) -> int | None:
    for event in events:
        if event.get("type") != "drawing.activated":
            continue
        drawing = event["payload"].get("drawing")
        if (isinstance(drawing, Mapping) and drawing.get("id") == FOUNDATION_DRAWING
                and event["object"].get("id") == FOUNDATION_DRAWING
                and event["actor"].get("role") == "supervisor"):
            return event["seq"]
    return None


def _seq_order[Event: Mapping[str, Any]](events: Iterable[Event]) -> list[Event]:
    rows = list(events)
    # The public recovery API also accepts timestamp-only fixtures in input order.
    return sorted(rows, key=lambda row: row["seq"]) if all(type(row.get("seq")) is int for row in rows) else rows


def prefix_effective_times[Event: Mapping[str, Any]](
    events: Iterable[Event],
) -> Iterator[tuple[Event, datetime]]:
    effective = None
    for row in _seq_order(events):
        if (stamp := parse_at(row.get("at"))) is None:
            raise EventTimeError()
        effective = stamp if effective is None else max(effective, stamp)
        yield row, effective


def compute_write_effective_at(
    clock_read: datetime, predecessors: Iterable[Mapping[str, Any]],
) -> tuple[datetime, str]:
    clock_stamp = require_at(clock_read)
    effective = max((stamp for _, stamp in prefix_effective_times(predecessors)), default=clock_stamp)
    effective = max(clock_stamp, effective)
    return effective, format_effective_at(effective)


def format_effective_at(value: datetime) -> str:
    stamp = format_utc_ms(value)
    if require_at(stamp) == value:
        return stamp
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def visible_prefix_times[Event: Mapping[str, Any]](
    events: Iterable[Event], at: datetime | None,
) -> list[tuple[Event, datetime]]:
    cutoff = require_at(at) if at is not None else None
    # Validate every timestamp, including the suffix, to retain the recovery API's input contract.
    timed = list(prefix_effective_times(events))
    for index, (_, effective) in enumerate(timed):
        if cutoff is not None and effective > cutoff:
            return timed[:index]
    return timed


def visible_prefix[Event: Mapping[str, Any]](
    events: Iterable[Event], at: datetime | None, *,
    role_filter: Callable[[Event], bool] | None = None,
) -> list[Event]:
    return [row for row, _ in visible_prefix_times(events, at) if role_filter is None or role_filter(row)]


def classify_suffix[Event: Mapping[str, Any]](
    physical: Iterable[Event], visible: list[Event], *, relevant: Callable[[Event], bool],
    same_write: Callable[[Event], bool] = lambda row: False,
) -> tuple[str, Event | None]:
    """Classify by seq alone. A conflicting row takes precedence over a replay."""
    head = visible[-1]["seq"] if visible else 0
    replay = None
    for row in physical:
        if row["seq"] <= head:
            continue
        if same_write(row):
            if replay is not None:
                return "conflict", row
            replay = row
        elif relevant(row):
            return "conflict", row
    return ("clear", None) if replay is None else ("defer", replay)


def same_instant(left: object, right: object) -> bool:
    first, second = parse_at(left), parse_at(right)
    return first is not None and second is not None and first.astimezone(UTC) == second.astimezone(UTC)


def is_at_or_before(value: object, cutoff: object) -> bool:
    start, end = parse_at(value), parse_at(cutoff)
    return start is not None and end is not None and start <= end


def is_before(value: object, cutoff: object) -> bool:
    start, end = parse_at(value), parse_at(cutoff)
    return start is not None and end is not None and start < end


def is_unexpired(expires_at: object, *, at: object) -> bool:
    return is_before(at, expires_at)


def is_active_window(start: object, expires_at: object, *, at: object) -> bool:
    return is_at_or_before(start, at) and is_unexpired(expires_at, at=at)


def elapsed_at_least(start: object, *, at: object, duration: timedelta) -> bool:
    return require_at(at) - require_at(start) >= duration


def elapsed_whole_days_at_least(start: datetime, *, at: datetime, days: int) -> bool:
    return (require_at(at) - require_at(start)).days >= days


def completion_at(start: datetime, observed: datetime) -> datetime:
    return max(require_at(start).astimezone(UTC), require_at(observed).astimezone(UTC))


def observation_at(observed: datetime, event_at: str) -> datetime:
    """Refresh a read cutoff after a just-committed ledger event."""
    return max(require_at(observed), require_at(event_at))


def within_future_tolerance(value: object, *, clock_read: datetime) -> bool:
    return require_at(value) - require_at(clock_read) <= LEGACY_FUTURE_TOLERANCE


@dataclass(frozen=True)
class TimeAnomalies:
    historical_inversions: tuple[Mapping[str, Any], ...]
    future_events: tuple[Mapping[str, Any], ...]


def inspect_time_anomalies(events: Iterable[Mapping[str, Any]], *, at: datetime) -> TimeAnomalies:
    inversions, future = [], []
    for event, effective in prefix_effective_times(events):
        stamp = require_at(event["at"])
        if stamp < effective:
            inversions.append(event)
        if not within_future_tolerance(stamp, clock_read=at):
            future.append(event)
    return TimeAnomalies(tuple(inversions), tuple(future))
