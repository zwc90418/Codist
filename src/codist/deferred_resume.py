"""Pure REQ-165 projection over ledger facts, not a task-state transition."""

from collections.abc import Callable, Collection, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from .flow_model import FIELD_OUT_OF_RANGE, RESUME_AFTER, Issue, validate_skip_payload


HINT_FACTS = frozenset({"task.skipped", "task.resumed", "task.accepted"})
_LIFECYCLE = HINT_FACTS - {"task.accepted"}
_UNSCOPED = ""


def is_lifecycle(kind: str, payload: Any) -> bool:
    return kind in _LIFECYCLE and isinstance(payload, dict)


def needs_history(obj: dict, payload: dict) -> bool:
    return RESUME_AFTER in payload or task_fact_drawing(obj, payload, _UNSCOPED) == _UNSCOPED


def task_fact_drawing(
    obj: Mapping[str, Any], payload: Mapping[str, Any], contextual_owner: str | None = None,
) -> str | None:
    """Resolve the drawing owner; conflicting task coordinates are not evidence."""
    kind, identity = obj.get("kind"), obj.get("id")
    if not isinstance(identity, str) or not identity:
        return None
    revisions = [obj[key] for key in ("rev", "revision") if key in obj]
    if any(type(revision) is not int or revision < 1 for revision in revisions) or len(set(revisions)) > 1:
        return None
    if kind == "drawing":
        object_owner = identity
    elif kind == "task":
        owner, separator, task = identity.partition("/")
        if not owner or (task if separator else owner) != payload.get("task_id"):
            return None
        object_owner = owner if separator else None
    else:
        return None
    payload_owner = payload.get("drawing_id")
    if "drawing_id" in payload and (not isinstance(payload_owner, str) or not payload_owner):
        return None
    if object_owner and payload_owner and object_owner != payload_owner:
        return None
    return object_owner or payload_owner or contextual_owner


def lifecycle_owner(event: Mapping[str, Any]) -> str | None:
    """Return the recorded owner, empty for unattributed history, or None for invalid coordinates."""
    payload = event["payload"]
    if "object" not in event:
        owner = payload.get("drawing_id", _UNSCOPED)
        return owner if isinstance(owner, str) else None
    return task_fact_drawing(event["object"], payload, _UNSCOPED)


def ambiguous_lifecycle(events: Iterable[dict]) -> list[dict]:
    return [{"seq": event["seq"], "reason": "missing_drawing_id" if owner == _UNSCOPED else "invalid_task_coordinates"}
            for event in events if event["type"] in _LIFECYCLE and not (owner := lifecycle_owner(event))]


@dataclass(frozen=True, slots=True)
class TaskRegistration:
    registration: dict
    registration_seq: int
    activation_seq: int | None


TaskScopes = dict[int, tuple[TaskRegistration, bool]]


class DrawingContext:
    """Replay verified drawing coordinates in seq order for reads and append admission."""

    def __init__(self) -> None:
        self._registrations: dict[tuple[str, int], dict] = {}
        self._latest: dict[str, int] = {}
        self._activations: dict[str, dict] = {}
        self._closed: set[str] = set()

    def record(self, event: dict) -> dict | None:
        kind, payload = event["type"], event["payload"]
        if kind == "drawing.validated":
            owner, revision = payload["drawing_id"], payload["revision"]
            self._registrations[owner, revision] = event
            self._latest[owner] = max(revision, self._latest.get(owner, 0))
        elif kind == "drawing.activated":
            identity = payload["drawing"]
            owner = identity["id"]
            if (owner, identity["rev"]) in self._registrations:
                self._activations.pop(owner, None)
                self._activations[owner] = event
                return identity
        elif kind == "drawing.closed":
            self._closed.add(payload["drawing_id"])
        elif kind == "drawing.reopened":
            self._closed.discard(payload["drawing_id"])
        return None

    def _active_event(self) -> dict | None:
        for owner in reversed(self._activations):
            if owner not in self._closed:
                return self._activations[owner]
        return None

    def active_registration(self) -> tuple[dict | None, dict]:
        if active := self._active_event():
            identity = active["payload"]["drawing"]
            return identity, self._registrations[identity["id"], identity["rev"]]["payload"]
        return None, {}

    def task_registration(self, obj: dict, payload: dict) -> TaskRegistration | None:
        owner = task_fact_drawing(obj, payload, _UNSCOPED)
        activation = None
        if owner == _UNSCOPED:
            activation = self._active_event()
            owner = activation and activation["payload"]["drawing"]["id"]
        revision = obj.get("rev", obj.get("revision"))
        if revision is None:
            activation = self._activations.get(owner)
            revision = activation["payload"]["drawing"]["rev"] if activation else self._latest.get(owner)
        if type(revision) is int and (registered := self._registrations.get((owner, revision))):
            return TaskRegistration(registered["payload"], registered["seq"], activation and activation["seq"])
        return None


def prepare_lifecycle_payload(
    kind: str, obj: dict, payload: dict, events: list[dict], allowed_roles: Callable[[str], Collection[str]],
) -> tuple[dict, Issue | None]:
    """Pin new skip/resume ownership; keep a genuinely unscoped legacy payload unchanged."""
    owner = task_fact_drawing(obj, payload, _UNSCOPED)
    if owner is None:
        return payload, Issue(FIELD_OUT_OF_RANGE, f"{kind} 的 object 与 payload 任务归属冲突或无效")
    context = DrawingContext()
    for event in events:
        if event["actor"]["role"] in allowed_roles(event["type"]):
            context.record(event)
    if kind == "task.skipped" and RESUME_AFTER in payload:
        scope = context.task_registration(obj, payload)
        if issue := validate_skip_payload(payload, scope.registration["task_ids"] if scope else ()):
            return payload, issue
    if not owner:
        active, _ = context.active_registration()
        owner = active and active["id"]
    return (payload | {"drawing_id": owner} if owner else payload), None


def task_scopes(events: list[dict], visible_seqs: set[int]) -> TaskScopes:
    """Resolve owners from sequence and mark which exact revisions are visible as of the cutoff."""
    visible_context = DrawingContext()
    sequence_context = visible_context if len(visible_seqs) == len(events) else DrawingContext()
    scopes = {}
    for event in events:
        sequence_context.record(event)
        if event["seq"] not in visible_seqs:
            continue
        if visible_context is not sequence_context:
            visible_context.record(event)
        if event["type"] in HINT_FACTS:
            obj, payload = event["object"], event["payload"]
            if scope := sequence_context.task_registration(obj, payload):
                revision_visible = (visible_context is sequence_context
                                    or scope == visible_context.task_registration(obj, payload))
                scopes[event["seq"]] = scope, revision_visible
    return scopes


def resume_hint(
    skipped_record: Mapping[str, Any],
    events: Iterable[Mapping[str, Any]],
    closed_milestones: Collection[str],
) -> dict[str, Any] | None:
    """Use scoped facts (type, drawing_id, revision, task_id, seq); skip adds its payload and milestone."""
    dependency = skipped_record.get(RESUME_AFTER)
    if skipped_record.get("kind") != "deferred" or not dependency:
        return None
    if skipped_record.get("milestone") in closed_milestones:
        return None

    drawing_id, revision = skipped_record["drawing_id"], skipped_record["revision"]
    original, skip_seq = skipped_record["task_id"], skipped_record["seq"]
    accepted_seq = None
    for event in events:
        if event["drawing_id"] != drawing_id:
            continue
        if (event["task_id"] == original and event["seq"] > skip_seq
                and event["type"] in _LIFECYCLE):
            return None
        if (event["type"] == "task.accepted" and event["revision"] == revision
                and event["task_id"] == dependency):
            accepted_seq = max(accepted_seq or 0, event["seq"])
    if accepted_seq is None:
        return None
    return {
        "drawing_id": drawing_id, "revision": revision, "task_id": original,
        "skip_seq": skip_seq, RESUME_AFTER: dependency, "accepted_seq": accepted_seq,
        "hint": "待恢复原任务",
    }


def resume_hints(
    events: list[dict], scopes: TaskScopes, milestone_for: Callable[[dict], str | None],
) -> list[dict]:
    """Index acceptance by exact revision, but retire hints by drawing and task."""
    accepted, lifecycle, skips = {}, {}, {}
    closed_milestones = set()
    for event in events:
        kind, payload, seq = event["type"], event["payload"], event["seq"]
        if kind == "milestone.closed":
            closed_milestones.add(payload["milestone_id"])
        if kind not in HINT_FACTS:
            continue
        task_id = payload["task_id"]
        fact = {"type": kind, "task_id": task_id, "seq": seq}
        if kind in _LIFECYCLE:
            if not (owner := lifecycle_owner(event)):
                continue
            lifecycle[owner, task_id] = fact | {"drawing_id": owner}
        coordinates = scopes.get(seq)
        if coordinates is None or not coordinates[1]:
            continue
        registration = coordinates[0].registration
        owner, revision = registration["drawing_id"], registration["revision"]
        fact.update(drawing_id=owner, revision=revision)
        if kind == "task.accepted":
            accepted[owner, revision, task_id] = fact
        elif (kind == "task.skipped" and RESUME_AFTER in payload
              and validate_skip_payload(payload, registration["task_ids"]) is None):
            skips[owner, task_id] = ({**payload, **fact}, registration)

    hints = []
    for (owner, task_id), (skip, registration) in skips.items():
        dependency = accepted.get((owner, skip["revision"], skip[RESUME_AFTER]))
        if dependency is None:
            continue
        milestone = registration.get("milestone")
        history = (lifecycle[owner, task_id], dependency)
        if hint := resume_hint({**skip, "milestone": milestone}, history, closed_milestones):
            if milestone is None and closed_milestones and milestone_for(registration) in closed_milestones:
                continue
            hints.append(hint)
    return hints
