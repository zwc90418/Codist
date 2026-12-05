"""Read-only L3 historical query, compact summaries, and shared verified-event loader."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import deferred_resume, ledger_core, ledger_store
from .canonical import canonical_bytes

_POSITIVE_INT = re.compile(r"[0-9]+\Z")
_DRAWING_PREFIX = re.compile(r"(?i)DRW-[0-9]+\Z")
_SUMMARY_KEYS = (
    "arch_id", "attempted_type", "blocked_code", "code", "commit", "decision",
    "degraded", "dispatch_id", "disposition", "drawing_id", "epoch", "error_class",
    "exit_code", "expires_at", "fid", "grant_id", "group_id", "kind", "milestone",
    "milestone_id", "mode", "note_id", "note_seq", "outcome", "prd_id", "proposal_id",
    "resume_after", "review_id", "revision", "stage", "superseded_by", "target",
    "task_id", "tier", "to", "verdict", "worker_type",
)


class ViewInputError(ValueError):
    """Coded input or stage-gating refusal for ledger projections and queries."""

    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(detail)


@dataclass(frozen=True, slots=True)
class _ObjectMatcher:
    raw: str
    kind: str | None
    obj_id: str
    rev: int | None


@dataclass(frozen=True, slots=True)
class QueryFilter:
    """Validated L3 query filter parameters."""

    task: str | None = None
    obj: str | None = None
    event_type: str | None = None
    since_seq: int | None = None
    _obj_matcher: _ObjectMatcher | None = None


def moment(value: Any) -> datetime | None:
    """Parse a timezone-aware ISO-8601 timestamp; return None if naive or invalid."""
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.utcoffset() is not None else None


def load_verified_events(
    root: str | Path, *, now: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Load verified, role-checked events and filter by injected clock ``at <= now``."""
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    base = Path(root)
    if ledger_store.empty_skeleton(base):
        return [], []
    ledger = ledger_store.Ledger(base)
    head = ledger._read_head()
    stored = ledger.verified_events()
    if head:
        seq = head["last_seq"]
        if len(stored) < seq or stored[seq - 1]["seq"] != seq or stored[seq - 1]["hash"] != head["last_hash"]:
            raise ledger_core.LedgerError(
                f"{head['segment']} seq={seq}: 链尾短缺或与 HEAD 不符",
                code="E_SEGMENT_TAMPERED",
            )
    verified = [e for e in stored if e["actor"]["role"] in ledger_core.allowed_roles(e["type"])]
    events = [e for e in verified if (at := moment(e["at"])) is not None and at <= now]
    return verified, events


def _bad_text(value: Any) -> bool:
    return (not isinstance(value, str) or not value or value != value.strip()
            or any(ch.isspace() or ord(ch) < 32 for ch in value))


def _norm_drawing(value: str) -> str:
    return value.upper() if _DRAWING_PREFIX.fullmatch(value) else value


def _parse_positive_int(value: int | str, label: str) -> int:
    if type(value) is int:
        if value >= 1:
            return value
        raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"{label} must be a positive integer, got {value!r}")
    if isinstance(value, str) and _POSITIVE_INT.fullmatch(value):
        stripped = value.lstrip("0")
        if not stripped:
            raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"{label} must be a positive integer")
        try:
            return int(stripped)
        except ValueError as exc:
            raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"{label} integer exceeds conversion limit") from exc
    raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"{label} must be a positive integer, got {value!r}")


def _parse_task(value: str | None) -> str | None:
    if value is None:
        return None
    if _bad_text(value):
        raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"--task must be a non-empty task reference, got {value!r}")
    if "/" not in value:
        return value
    parts = value.split("/")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"--task must be Txx or DRW-xxxx/Txx, got {value!r}")
    return f"{_norm_drawing(parts[0])}/{parts[1]}"


def _parse_object(value: str | None) -> _ObjectMatcher | None:
    if value is None:
        return None
    if _bad_text(value):
        raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"--object must be a non-empty object reference, got {value!r}")
    kind, rest = None, value
    if ":" in value:
        prefix, rest = value.split(":", 1)
        if prefix not in ledger_core.OBJECT_KINDS or not rest:
            raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"--object has unknown kind or empty id: {value!r}")
        kind = prefix
    elif "/" in value and value.split("/", 1)[0] in ledger_core.OBJECT_KINDS:
        kind, rest = value.split("/", 1)
        if not rest:
            raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"--object has empty id: {value!r}")
    rev = None
    if "@" in rest:
        obj_id, rev_text = rest.rsplit("@", 1)
        if not obj_id:
            raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"--object must specify an object id: {value!r}")
        rev = _parse_positive_int(rev_text, "--object revision")
    else:
        obj_id = rest
    if not obj_id:
        raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"--object must specify an object id: {value!r}")
    return _ObjectMatcher(raw=value, kind=kind, obj_id=obj_id, rev=rev)


def validate_filters(
    *, task: str | None = None, obj: str | None = None,
    event_type: str | None = None, since_seq: int | str | None = None,
) -> QueryFilter:
    """Validate all four L3 query filters fail-closed before touching disk."""
    parsed_seq = None if since_seq is None else _parse_positive_int(since_seq, "--since-seq")
    if event_type is not None and (not isinstance(event_type, str) or event_type not in ledger_core.EVENT_TYPES):
        raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"--type is not a registered event type: {event_type!r}")
    matcher = _parse_object(obj)
    return QueryFilter(
        task=_parse_task(task), obj=matcher.raw if matcher else None,
        event_type=event_type, since_seq=parsed_seq, _obj_matcher=matcher,
    )


def _split_task(text: Any, fallback_drawing: str | None) -> tuple[str | None, str | None]:
    if not isinstance(text, str) or not text.strip():
        return None, None
    cleaned = text.strip()
    if "/" in cleaned:
        parts = cleaned.split("/")
        if len(parts) == 2 and parts[0] and parts[1]:
            return _norm_drawing(parts[0]), parts[1]
    return fallback_drawing, cleaned


def _proposal_task(
    obj: Mapping[str, Any], payload: Mapping[str, Any], drw_now: str | None,
) -> tuple[str | None, str | None]:
    obj_drw, obj_tid = None, None
    if obj.get("kind") == "drawing" and isinstance(obj.get("id"), str) and obj["id"]:
        obj_drw = _norm_drawing(obj["id"])
    elif obj.get("kind") == "task":
        obj_drw, obj_tid = _split_task(obj.get("id"), None)
    pay_drw = _norm_drawing(payload["drawing_id"]) if isinstance(payload.get("drawing_id"), str) and payload["drawing_id"] else None
    if "drawing_id" in payload and pay_drw is None:
        return None, None
    tid_drw, pay_tid = _split_task(payload.get("task_id"), None) if "task_id" in payload else (None, None)
    if "task_id" in payload and pay_tid is None:
        return None, None
    drws = {d for d in (obj_drw, pay_drw, tid_drw) if d is not None}
    tids = {t for t in (obj_tid, pay_tid) if t is not None}
    if len(drws) > 1 or len(tids) != 1:
        return None, None
    return (next(iter(drws)) if drws else drw_now), next(iter(tids))


def _resolve_event_tasks(events: list[dict[str, Any]]) -> dict[int, tuple[str | None, str | None]]:
    """Derive deterministic (drawing_id, task_id) coordinates per event seq."""
    context = deferred_resume.DrawingContext()
    dispatches: dict[str, tuple[str | None, str | None]] = {}
    reviews: dict[str, tuple[str | None, str | None]] = {}
    proposals: dict[str, tuple[str | None, str | None]] = {}
    coords: dict[int, tuple[str | None, str | None]] = {}
    for event in events:
        context.record(event)
        active = context.active_registration()[0]
        drw_now = active["id"] if active else None
        kind, payload, obj = event["type"], event["payload"], event["object"]
        coord: tuple[str | None, str | None] = (None, None)
        if kind == ledger_core.DISPATCH_REQUESTED:
            target, tid = payload.get("target"), payload.get("task_id")
            if isinstance(target, str) and "/" in target:
                drw, ptid = _split_task(target, None)
                coord = (None, None) if (tid and ptid and tid != ptid) else (drw, tid or ptid)
            elif isinstance(tid, str) and tid.strip():
                coord = (drw_now, tid.strip())
            if coord[1]:
                dispatches[payload["dispatch_id"]] = coord
        elif kind in ledger_core.DISPATCH_EVENT_TYPES:
            prev = dispatches.get(payload["dispatch_id"], (None, None))
            tid = payload.get("task_id")
            if tid and prev[1] and tid != prev[1]:
                coord = (None, None)
            elif resolved_tid := tid or prev[1]:
                coord = (prev[0] or drw_now, resolved_tid)
                if not prev[1]:
                    dispatches[payload["dispatch_id"]] = coord
        elif kind == "review.requested":
            prev = dispatches.get(payload["dispatch_id"], (None, None))
            tid = payload.get("task_id")
            if obj.get("kind") == "task":
                coord = _split_task(obj.get("id"), prev[0] or drw_now)
            elif tid and prev[1] and tid != prev[1]:
                coord = (None, None)
            elif resolved_tid := tid or prev[1]:
                coord = (prev[0] or drw_now, resolved_tid)
            if coord[1]:
                reviews[payload["review_id"]] = coord
        elif kind == "review.received":
            coord = reviews.get(payload["review_id"]) or dispatches.get(payload["dispatch_id"], (None, None))
            if obj.get("kind") == "task":
                coord = _split_task(obj.get("id"), coord[0] or drw_now)
        elif kind.startswith("finding."):
            coord = reviews.get(payload.get("review_id", ""), (None, None))
            if obj.get("kind") == "task":
                coord = _split_task(obj.get("id"), coord[0] or drw_now)
        elif kind.startswith("task."):
            owner = deferred_resume.task_fact_drawing(obj, payload, drw_now or "")
            if owner is not None:
                coord = (_norm_drawing(owner) if owner else None, payload["task_id"])
        elif kind == "grant.issued":
            coord = _split_task(payload.get("task"), drw_now)
        elif kind == "proposal.raised":
            coord = _proposal_task(obj, payload, drw_now)
            if coord[1]:
                proposals[payload["proposal_id"]] = coord
        elif kind == "proposal.decided":
            coord = proposals.get(payload.get("proposal_id", ""), (None, None))
        elif kind == "operator.override" and isinstance(payload.get("scope"), Mapping) and payload["scope"].get("task_id"):
            drw = payload["scope"].get("drawing_id") or drw_now
            coord = (_norm_drawing(drw) if drw else None, payload["scope"]["task_id"])
        elif isinstance(payload.get("object"), Mapping) and payload["object"].get("kind") == "task":
            coord = _split_task(payload["object"].get("id"), drw_now)
        elif obj.get("kind") == "task":
            coord = _split_task(obj.get("id"), drw_now)
        coords[event["seq"]] = coord
    return coords


def _matches_task(task_filter: str, coord: tuple[str | None, str | None]) -> bool:
    drw, tid = coord
    if tid is None:
        return False
    if "/" in task_filter:
        want_drw, want_tid = task_filter.split("/", 1)
        return drw == want_drw and tid == want_tid
    return tid == task_filter


def _matches_one_obj(candidate: Any, matcher: _ObjectMatcher) -> bool:
    if not isinstance(candidate, Mapping):
        return False
    if matcher.kind is not None and candidate.get("kind") != matcher.kind:
        return False
    if candidate.get("id") != matcher.obj_id:
        return False
    return matcher.rev is None or candidate.get("rev", candidate.get("revision")) == matcher.rev


def _extract_receipt_paths(event: dict[str, Any]) -> list[str]:
    """Return archive receipt/artifact path strings referenced by an event without disk IO."""
    kind, payload = event["type"], event["payload"]
    candidates: list[Any] = []
    if kind == ledger_core.DISPATCH_ENDED:
        candidates.extend((payload.get("receipt"), payload.get("review")))
        if isinstance(excerpt := payload.get("excerpt"), Mapping):
            candidates.extend((excerpt.get("path"), excerpt.get("envelope_path")))
    elif kind == ledger_core.DISPATCH_REQUESTED and isinstance(payload.get("prompt"), Mapping):
        candidates.append(payload["prompt"].get("path"))
    elif kind == "review.received" and isinstance(payload.get("report"), Mapping):
        candidates.append(payload["report"].get("path"))
    elif kind == "review.requested" and isinstance(pkg := payload.get("package"), Mapping):
        candidates.append(pkg.get("path"))
        if isinstance(artifact := pkg.get("artifact"), Mapping):
            candidates.append(artifact.get("path"))
    elif kind in {"arch.registered", "supervisor.handover"} and isinstance(payload.get("snapshot"), Mapping):
        candidates.append(payload["snapshot"].get("path"))
    return sorted({value for value in candidates if isinstance(value, str) and value.strip()})


def _summarize_event(event: dict[str, Any], coord: tuple[str | None, str | None]) -> tuple[dict[str, Any], list[str]]:
    payload, obj, actor_raw = event["payload"], event["object"], event["actor"]
    summary = {k: payload[k] for k in _SUMMARY_KEYS if k in payload and type(payload[k]) in (str, int, bool)}
    if event["type"] == "review.received" and isinstance(payload.get("counts"), Mapping):
        if counts := {k: v for k, v in sorted(payload["counts"].items()) if type(v) is int}:
            summary["counts"] = counts
    actor = {"role": actor_raw["role"]}
    if "id" in actor_raw:
        actor["id"] = actor_raw["id"]
    receipts = _extract_receipt_paths(event)
    item: dict[str, Any] = {
        "seq": event["seq"], "at": event["at"], "type": event["type"], "actor": actor,
        "object": {k: obj[k] for k in ("kind", "id", "rev", "revision") if k in obj},
        "summary": summary,
    }
    if event.get("cause_seq") is not None:
        item["cause_seq"] = event["cause_seq"]
    if coord[1] is not None:
        item["task"] = f"{coord[0]}/{coord[1]}" if coord[0] else coord[1]
    if receipts:
        item["receipt_paths"] = receipts
    return item, receipts


def project_l3(events: list[dict[str, Any]], flt: QueryFilter) -> dict[str, Any]:
    """Deterministically project compact L3 summaries and receipt path references."""
    ordered = sorted(events, key=lambda item: item["seq"])
    coords = _resolve_event_tasks(ordered)
    items: list[dict[str, Any]] = []
    all_receipts: set[str] = set()
    for event in ordered:
        if flt.since_seq is not None and event["seq"] < flt.since_seq:
            continue
        if flt.event_type is not None and event["type"] != flt.event_type:
            continue
        coord = coords[event["seq"]]
        if flt.task is not None and not _matches_task(flt.task, coord):
            continue
        if flt._obj_matcher is not None and not (
            _matches_one_obj(event.get("object"), flt._obj_matcher)
            or _matches_one_obj(event.get("payload", {}).get("object"), flt._obj_matcher)
        ):
            continue
        summary, receipts = _summarize_event(event, coord)
        items.append(summary)
        all_receipts.update(receipts)
    return {
        "tier": 3,
        "filters": {"task": flt.task, "object": flt.obj, "type": flt.event_type, "since_seq": flt.since_seq},
        "total": len(items), "events": items, "receipt_paths": sorted(all_receipts),
    }


def build_tier3(events: list[dict[str, Any]]) -> bytes:
    """Canonical L3 projection bytes from already-verified, clock-filtered events."""
    return canonical_bytes(project_l3(events, QueryFilter()))


class LedgerQuery:
    """Read-only L3 historical query authority (DRW-0026 ledger_query#LedgerQuery)."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def query(
        self, *, now: datetime, task: str | None = None, obj: str | None = None,
        event_type: str | None = None, since_seq: int | str | None = None,
    ) -> dict[str, Any]:
        flt = validate_filters(task=task, obj=obj, event_type=event_type, since_seq=since_seq)
        _, events = load_verified_events(self.root, now=now)
        return project_l3(events, flt)

    def query_bytes(
        self, *, now: datetime, task: str | None = None, obj: str | None = None,
        event_type: str | None = None, since_seq: int | str | None = None,
    ) -> bytes:
        return canonical_bytes(
            self.query(now=now, task=task, obj=obj, event_type=event_type, since_seq=since_seq)
        )
