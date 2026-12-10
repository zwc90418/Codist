"""Time rules for verified ledger histories, independent of I/O and clocks."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from types import MappingProxyType
from typing import Any, ClassVar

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


def visible_prefix_on_local_date[Event: Mapping[str, Any]](
    events: Iterable[Event], today: date, *,
    role_filter: Callable[[Event], bool] | None = None,
) -> list[Event]:
    timed = list(prefix_effective_times(events))
    cutoff = len(timed)
    for index, (_, effective) in enumerate(timed):
        if effective.astimezone().date() > today:
            cutoff = index
            break
    return [row for row, _ in timed[:cutoff] if role_filter is None or role_filter(row)]


def same_date(left: object, right: object) -> bool:
    return require_at(left).date() == require_at(right).date()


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


class SuffixPolicyKind(StrEnum):
    IDEMPOTENT_RETURN = "idempotent_return"
    IDEMPOTENT_DEFER = "idempotent_defer"
    UNIQUE_LIFECYCLE = "unique_lifecycle"
    AUDIT_APPEND_ONLY = "audit_append_only"


class WriteStatus(StrEnum):
    APPENDED_VISIBLE = "appended_visible"
    APPENDED_HIDDEN = "appended_hidden"
    REPLAYED_VISIBLE = "replayed_visible"
    DEFERRED_HIDDEN = "deferred_hidden"
    CONFLICT = "conflict"
    REJECTED = "rejected"


@dataclass(frozen=True)
class SuffixPolicy:
    kind: SuffixPolicyKind
    allow_visible_replay: bool
    hidden_same_write: str
    hidden_relevant: str
    enforce_cas: bool = True
    IDEMPOTENT_RETURN: ClassVar[SuffixPolicy]
    IDEMPOTENT_DEFER: ClassVar[SuffixPolicy]
    UNIQUE_LIFECYCLE: ClassVar[SuffixPolicy]
    AUDIT_APPEND_ONLY: ClassVar[SuffixPolicy]


SuffixPolicy.IDEMPOTENT_RETURN = SuffixPolicy(SuffixPolicyKind.IDEMPOTENT_RETURN, True, "defer", "conflict")
SuffixPolicy.IDEMPOTENT_DEFER = SuffixPolicy(SuffixPolicyKind.IDEMPOTENT_DEFER, True, "defer", "defer")
SuffixPolicy.UNIQUE_LIFECYCLE = SuffixPolicy(SuffixPolicyKind.UNIQUE_LIFECYCLE, False, "conflict", "conflict")
SuffixPolicy.AUDIT_APPEND_ONLY = SuffixPolicy(SuffixPolicyKind.AUDIT_APPEND_ONLY, False, "append", "append")


@dataclass(frozen=True)
class WriteView:
    visible: tuple[Mapping[str, Any], ...]
    gate_at: datetime
    stamp_at: str
    monotonic: bool
    foundation_seq: int | None
    visible_head_seq: int
    visible_head_hash: str | None
    validation_at: datetime | None = None


def freeze_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: freeze_value(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze_value(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(freeze_value(item) for item in value)
    return value


def thaw_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: thaw_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [thaw_value(item) for item in value]
    return value


def parse_legacy_stamp(explicit_at: str) -> tuple[datetime, str]:
    return require_at(explicit_at), explicit_at


@dataclass(frozen=True)
class WritePlan:
    action: str
    event_type: str | None = None
    actor: Mapping[str, str] | None = None
    obj: Mapping[str, Any] | None = None
    payload: Mapping[str, Any] | None = None
    cause_seq: int | None = None
    key_match: Callable[[Mapping[str, Any]], bool] | None = None
    semantic_match: Callable[[Mapping[str, Any]], bool] | None = None
    relevant: Callable[[Mapping[str, Any]], bool] | None = None
    error_code: str | None = None
    error_detail: str | None = None

    @classmethod
    def append(
        cls, event_type: str, actor: Mapping[str, str], obj: Mapping[str, Any], payload: Mapping[str, Any], *,
        cause_seq: int | None = None, key_match: Callable[[Mapping[str, Any]], bool] | None = None,
        semantic_match: Callable[[Mapping[str, Any]], bool] | None = None,
        relevant: Callable[[Mapping[str, Any]], bool] | None = None,
    ) -> WritePlan:
        return cls(
            action="append", event_type=event_type, actor=freeze_value(actor), obj=freeze_value(obj),
            payload=freeze_value(payload), cause_seq=cause_seq, key_match=key_match,
            semantic_match=semantic_match, relevant=relevant,
        )

    @classmethod
    def reject(cls, code: str, detail: str) -> WritePlan:
        return cls(action="reject", error_code=code, error_detail=detail)


@dataclass(frozen=True)
class WriteOutcome:
    status: WriteStatus
    entrypoint_id: str
    gate_at: datetime | None
    stamp_at: str | None
    expected_head: str | None
    observed_head: str | None
    committed_head: str | None
    event: Mapping[str, Any] | None = None
    post_visible: bool = False
    error_code: str | None = None
    error_detail: str | None = None
    conflict_seq: int | None = None

    def event_dict(self) -> dict[str, Any]:
        if self.event is None:
            raise ValueError("WriteOutcome has no committed event")
        return thaw_value(self.event)


def build_write_view(
    physical: Iterable[Mapping[str, Any]], *, gate_at: datetime, stamp_at: str, foundation_seq: int | None,
    validation_at: datetime | None = None,
) -> WriteView:
    rows = visible_prefix(physical, gate_at)
    return WriteView(
        visible=tuple(freeze_value(row) for row in rows), gate_at=require_at(gate_at), stamp_at=stamp_at,
        monotonic=foundation_seq is not None, foundation_seq=foundation_seq,
        visible_head_seq=rows[-1]["seq"] if rows else 0, visible_head_hash=rows[-1]["hash"] if rows else None,
        validation_at=validation_at,
    )


def is_event_visible(physical: Iterable[Mapping[str, Any]], event_seq: int, at: datetime) -> bool:
    return any(row["seq"] == event_seq for row in visible_prefix(physical, at))


def evaluate_write_gate(
    physical: Sequence[Mapping[str, Any]], visible: Sequence[Mapping[str, Any]],
    policy: SuffixPolicy, plan: WritePlan,
) -> tuple[WriteStatus | None, Mapping[str, Any] | None, str | None]:
    if plan.action == "reject":
        return WriteStatus.REJECTED, None, plan.error_detail
    if policy.kind == SuffixPolicyKind.AUDIT_APPEND_ONLY:
        return None, None, None
    key_match = plan.key_match or (lambda _row: False)
    semantic_match = plan.semantic_match or (lambda _row: False)
    relevant = plan.relevant or key_match
    frozen_visible = tuple(freeze_value(row) for row in visible)
    visible_hits = [row for row in frozen_visible if key_match(row)]
    if visible_hits:
        if not policy.allow_visible_replay:
            return WriteStatus.CONFLICT, visible_hits[0], "visible duplicate lifecycle key"
        if mismatch := next((row for row in visible_hits if not semantic_match(row)), None):
            return WriteStatus.CONFLICT, mismatch, "visible same-key semantic mismatch"
    visible_head = frozen_visible[-1]["seq"] if frozen_visible else 0
    same_writes, mismatches, conflicts = [], [], []
    for raw in _seq_order(physical):
        if raw["seq"] <= visible_head:
            continue
        row = freeze_value(raw)
        if key_match(row):
            (same_writes if semantic_match(row) else mismatches).append(row)
        elif relevant(row):
            conflicts.append(row)
    if mismatches:
        return WriteStatus.CONFLICT, mismatches[0], "hidden same-key semantic mismatch"
    if len(same_writes) > 1:
        return WriteStatus.CONFLICT, same_writes[1], "multiple hidden same-key writes"
    if same_writes and conflicts:
        return WriteStatus.CONFLICT, conflicts[0], "hidden same-key write interleaved with relevant conflict"
    if conflicts:
        return ((WriteStatus.DEFERRED_HIDDEN, None, "hidden relevant suffix pending")
                if policy.hidden_relevant == "defer"
                else (WriteStatus.CONFLICT, conflicts[0], "hidden relevant conflict"))
    if same_writes:
        return ((WriteStatus.DEFERRED_HIDDEN, None, "hidden same-key write pending")
                if policy.hidden_same_write == "defer"
                else (WriteStatus.CONFLICT, same_writes[0], "hidden duplicate lifecycle key"))
    if visible_hits:
        return WriteStatus.REPLAYED_VISIBLE, visible_hits[0], None
    return None, None, None
