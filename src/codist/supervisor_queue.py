"""Persistent pending order and supervisor queue decisions."""

from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal
from zoneinfo import ZoneInfo

from . import ledger_time_view
from .arch_schema import BLOCK as ARCH_BLOCK
from .canonical import content_hash
from .codes import OTHER_CODES
from .declarations import drawing_hash
from .deferred_resume import DrawingContext
from .drawing_parse import split_machine_body
from .drawing_schema import dependency_ref
from .ledger_core import revocation_refs
from .review_schema import finding

SCHEMA = "codist/supervisor-queue@1"
QUEUE_PATH = Path("run/supervisor/queue.json")
WAKE_PATH = QUEUE_PATH.with_name("wake_packet.json")
DRAWING_ID = re.compile(r"DRW-[0-9]+")
DIGEST = re.compile(r"[0-9a-f]{64}")
INVALID = "E_SUPERVISOR_QUEUE_INVALID"
CYCLE = "E_DEPENDS_CYCLE"
STAGE_CONFIRMATION = "design confirmation"
QUEUE_TZ = ZoneInfo("Asia/Shanghai")
Category = Literal["business_reject", "input_error", "conflict", "system_error"]


def delegate_anchor() -> dict[str, str]:
    return {
        "delegated_to": "codist.supervisor",
        "next_agent_action": "end_turn_and_wait_for_wake_without_host_goal",
    }


class QueueError(ValueError):
    def __init__(self, code: str, detail: str, kind: Category = "input_error") -> None:
        self.code, self.kind, self.detail = code, kind, detail
        self.fix = OTHER_CODES[code]["fix"]
        super().__init__(f"{code}: {detail} (fix: {self.fix})")


def _timestamp(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return datetime.fromisoformat(value).utcoffset() is not None
    except (ValueError, OverflowError):
        return False


def _unique_keys(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON member")
    return result


@dataclass(frozen=True)
class DrawingPin:
    drawing_id: str
    revision: int
    drawing_hash: str


@dataclass(frozen=True)
class PendingDrawing(DrawingPin):
    enqueued_at: str
    by: str


@dataclass(frozen=True)
class QueueState:
    epoch: int = 0
    updated_at: str | None = None
    pending: tuple[PendingDrawing, ...] = ()

    def document(self) -> dict:
        return {"schema": SCHEMA, "epoch": self.epoch, "updated_at": self.updated_at,
                "pending": [asdict(item) for item in self.pending]}


@dataclass(frozen=True)
class DrawingFacts:
    active: DrawingPin | None
    open_drawings: tuple[DrawingPin, ...]
    closed: Mapping[str, DrawingPin]
    registered: Mapping[tuple[str, int], DrawingPin]


@dataclass(frozen=True)
class TickDecision:
    action: Literal["active", "activated", "standby", "close"]
    active: DrawingPin | None = None
    milestone: str | None = None


def check_order(order: Sequence[DrawingPin], closed: Mapping[str, DrawingPin],
                dependencies: Callable[[DrawingPin], frozenset[str]]) -> None:
    positions = {item.drawing_id: index for index, item in enumerate(order)}
    for index, item in enumerate(order):
        for dependency in sorted(dependencies(item) - closed.keys()):
            if positions.get(dependency, len(order)) >= index:
                raise QueueError(CYCLE, f"{item.drawing_id} depends on {dependency}, which is not before it",
                                 "business_reject")


def drawing_facts(events: Sequence[dict]) -> DrawingFacts:
    context = DrawingContext()
    registered, opened, closed = {}, {}, {}
    for event in events:
        kind, payload = event["type"], event["payload"]
        identity = context.record(event)
        if kind in ("drawing.validated", "drawing.closed"):
            pin = DrawingPin(payload["drawing_id"], payload["revision"], payload["drawing_hash"])
            if kind == "drawing.validated":
                registered[(pin.drawing_id, pin.revision)] = pin
            else:
                closed[pin.drawing_id] = pin
        if identity is not None:
            owner = identity["id"]
            opened.pop(owner, None)
            opened[owner] = registered[(owner, identity["rev"])]
        if kind == "drawing.reopened":
            closed.pop(payload["drawing_id"], None)
    active, _ = context.active_registration()
    return DrawingFacts(opened[active["id"]] if active else None,
                        tuple(pin for owner, pin in reversed(opened.items()) if owner not in closed), closed, registered)


def dependencies(block: dict, owner: str) -> frozenset[str]:
    return frozenset(ref[0] for task in block["tasks"] for item in task["depends_on"]
                     if (ref := dependency_ref(item)) and ref[0] not in (None, owner))


def signed_arch(text: str, block: dict, grant: dict, now: datetime, events: Sequence[dict]) -> str | None:
    payload = grant["payload"]
    if stage_grant("arch", payload["object"], events, now) != grant:
        return None
    signed = {**block, "confirmation": {"by": "supervisor", "at": now.isoformat(),
              "capability_ref": payload["authorization"], "reason": payload["reason"]}}
    body = json.dumps(signed, ensure_ascii=False, indent=2, sort_keys=True)
    match = ARCH_BLOCK.search(text)
    start, end = match.span(1)
    return text[:start] + body + text[end:]


def signed_drawing(raw: bytes, block: dict, grant: dict, now: datetime) -> bytes:
    signed = {**block, "confirmation": {"by": "supervisor", "at": now.isoformat(),
              "capability_ref": grant["payload"]["authorization"], "drawing_hash": drawing_hash(block)}}
    prefix, suffix = split_machine_body(raw)
    body = json.dumps(signed, ensure_ascii=False, indent=2).encode("utf-8")
    return prefix + body + b"\n" + suffix


def register_drawing_candidate(root: Path, identity: dict, grant: dict, at: datetime,
                               register: Callable[..., list[dict[str, str]]]) -> list[dict[str, str]]:
    owner, revision = identity["id"], identity["revision"]
    if not DRAWING_ID.fullmatch(owner):
        raise QueueError(INVALID, "invalid candidate drawing ID")
    def sign(raw, block, moment, events):
        if (block.get("drawing_id"), block.get("revision")) == (owner, revision) and stage_grant("drawing", identity, events, moment) == grant:
            return signed_drawing(raw, block, grant, moment), grant["seq"]

    return register(root / "drawings" / f"{owner}.md", root=root, require_review_record=True, sign=sign)


def plan_confirmation_findings(expected, grant, revision, events, moment):
    identity = {"kind": "milestone", "id": "PLAN", "revision": expected}
    if not grant or type(expected) is not int or stage_grant("milestones", identity, events, moment) != grant:
        return [finding("E_CAPABILITY", "/confirmation/capability_ref", "锁内计划代签授权不成立")]
    if expected != revision:
        return [{"code": "E_HEAD_MISMATCH", "severity": "block", "path": "/revision",
                 "message": "锁内计划版本与原授权不一致"}]
    return []


def drawing_registration_time(event: dict | None, at: datetime) -> datetime:
    return ledger_time_view.compute_write_effective_at(at, [event])[0] if event else at


def confirmation_target(stage: str, facts: dict, state: QueueState, plan_rev: int) -> tuple[str, dict] | None:
    if stage == "done" or (stage in ("dispatch", "close") and state.epoch and not state.pending):
        return None
    stage = "drawing" if stage in ("dispatch", "close") else stage
    candidate = facts.get(f"{stage}_candidate") or {}
    if state.pending:
        head = state.pending[0]
        candidate = {"id": head.drawing_id, "revision": head.revision}
    if stage == "milestones":
        candidate = {"id": "PLAN", "revision": plan_rev}
    kind = "milestone" if stage == "milestones" else stage
    return stage, {"kind": kind, "id": candidate.get("id"), "revision": candidate.get("revision")}


def stage_grant(stage: str, identity: Mapping[str, object], events: Sequence[dict],
                now: datetime) -> dict | None:
    """Find the scoped grant for an exact confirmation, never authority to sign PRD."""
    kind = {"arch": "arch", "milestones": "milestone", "drawing": "drawing"}.get(stage)
    if kind is None or identity.get("kind") != kind or not identity.get("id"):
        return None
    revocations = [event for event in events if event["type"] == "grant.revoked"
                   and ledger_time_view.is_at_or_before(event["at"], now)]
    for event in reversed(events):
        if event["type"] != "grant.recorded":
            continue
        payload = event["payload"]
        if any(_revokes_grant(revocation, event) for revocation in revocations):
            continue
        ref_parts = payload["authorization"].rsplit(":", 1)
        if (payload["object"] == identity and len(ref_parts) == 2 and ref_parts[1] == STAGE_CONFIRMATION
                and ledger_time_view.is_active_window(event["at"], payload["expires_at"], at=now)):
            return event
    return None


def _revokes_grant(revocation, grant):
    sequences, refs = revocation_refs(revocation)
    return revocation["seq"] > grant["seq"] and (
        str(grant["seq"]) in sequences or grant["payload"]["authorization"] in refs
    )


def exhaustion(plan: dict, events: Sequence[dict], closed: Mapping[str, DrawingPin],
               block_for: Callable[[DrawingPin], dict]) -> TickDecision:
    confirmed = next((event["payload"] for event in reversed(events) if event["type"] == "milestones.confirmed"), None)
    if not confirmed or confirmed.get("plan_digest") != content_hash(plan):
        return TickDecision("standby")
    taken = {event["payload"]["milestone_id"] for event in events if event["type"] == "milestone.closed"}
    milestone = next((item["id"] for item in plan["milestones"] if item["id"] not in taken), None)
    required = {req for req, owner in plan["requirement_milestone"].items() if owner == milestone}
    covered = {req for pin in closed.values() if (block := block_for(pin)).get("milestone") == milestone
               and block.get("prd") == plan["prd"] for task in block["tasks"] for req in task.get("traces", {}).get("req_refs", ())}
    if milestone and required and required <= covered:
        return TickDecision("close", milestone=milestone)
    return TickDecision("standby")


def close_packet(milestone: str, head_seq: int, at: datetime) -> dict:
    return {
        "schema": "codist/supervisor-wake@1", "stage": "close", "trigger": "stage=close",
        "reason": "queue exhausted and closed drawings cover the milestone", "at": at.isoformat(),
        "milestone": milestone, "actions": ["close"], "evidence": ["run/supervisor/ops.jsonl"],
        "head_seq": head_seq, "missing_projection": "REQ-169",
    }


class SupervisorQueue:
    def __init__(self, root: Path, *, now_fn: Callable[[], datetime]) -> None:
        self.path = root / QUEUE_PATH
        self.now_fn = now_fn

    def read(self) -> QueueState:
        try:
            raw = self.path.read_bytes()
        except FileNotFoundError:
            return QueueState()
        except OSError as exc:
            raise QueueError(INVALID, str(exc), "system_error") from exc
        try:
            data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
            if not isinstance(data, dict) or set(data) != {"schema", "epoch", "updated_at", "pending"}:
                raise ValueError("unexpected fields")
            if (data["schema"] != SCHEMA or type(data["epoch"]) is not int or data["epoch"] < 1
                    or not _timestamp(data["updated_at"]) or not isinstance(data["pending"], list)):
                raise ValueError("invalid schema, epoch, timestamp or pending")
            pending = tuple(PendingDrawing(**item) for item in data["pending"])
            for item in pending:
                if (not DRAWING_ID.fullmatch(item.drawing_id) or type(item.revision) is not int
                        or item.revision < 1 or not DIGEST.fullmatch(item.drawing_hash)
                        or not _timestamp(item.enqueued_at) or not isinstance(item.by, str) or not item.by.strip()):
                    raise ValueError("invalid pending entry")
            if len({item.drawing_id for item in pending}) != len(pending):
                raise ValueError("duplicate pending drawing")
            return QueueState(data["epoch"], data["updated_at"], pending)
        except (TypeError, ValueError, RecursionError) as exc:
            raise QueueError(INVALID, f"invalid queue.json: {exc}") from exc

    @contextmanager
    def _locked(self) -> Iterator[None]:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.with_suffix(".lock").open("a+b") as lock:
                try:
                    if os.name == "nt":
                        import msvcrt

                        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except OSError as exc:
                    raise QueueError(INVALID, "queue lock unavailable", "conflict") from exc
                yield
        except OSError as exc:
            raise QueueError(INVALID, str(exc), "system_error") from exc

    def _write(self, before: QueueState, pending: tuple[PendingDrawing, ...], at: datetime) -> QueueState:
        state = QueueState(before.epoch + 1, at.astimezone(QUEUE_TZ).isoformat(), pending)
        temp = None
        try:
            with NamedTemporaryFile(dir=self.path.parent, prefix=".queue-", delete=False) as stream:
                temp = Path(stream.name)
                stream.write((json.dumps(state.document(), ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, self.path)
        finally:
            if temp is not None:
                temp.unlink(missing_ok=True)
        return state

    def add(self, select: Callable[[], DrawingPin], facts: Callable[[], DrawingFacts],
            dependencies: Callable[[DrawingPin], frozenset[str]], *, by: str) -> QueueState:
        with self._locked():
            state = self.read()
            snapshot, selected = facts(), select()
            self._check_new(state, snapshot, selected)
            now = self.now_fn()
            entry = PendingDrawing(selected.drawing_id, selected.revision, selected.drawing_hash,
                                   now.astimezone(QUEUE_TZ).isoformat(), by)
            pending = (*state.pending, entry)
            check_order((*snapshot.open_drawings, *pending), snapshot.closed, dependencies)
            return self._write(state, pending, now)

    @staticmethod
    def _check_new(state: QueueState, snapshot: DrawingFacts, selected: DrawingPin) -> None:
        if (selected.drawing_id in snapshot.closed
                or any(item.drawing_id == selected.drawing_id for item in (*snapshot.open_drawings, *state.pending))):
            raise QueueError(INVALID, f"{selected.drawing_id} is already active, pending or closed", "conflict")

    def drop(self, drawing_id: str, facts: Callable[[], DrawingFacts],
             dependencies: Callable[[DrawingPin], frozenset[str]]) -> QueueState:
        with self._locked():
            state, snapshot = self.read(), facts()
            pending = tuple(item for item in state.pending if item.drawing_id != drawing_id)
            if pending == state.pending:
                raise QueueError(INVALID, f"{drawing_id} is not pending", "conflict")
            check_order((*snapshot.open_drawings, *pending), snapshot.closed, dependencies)
            return self._write(state, pending, self.now_fn())

    def push_repair(self, select: Callable[[], DrawingPin], facts: Callable[[], DrawingFacts],
                    dependencies: Callable[[DrawingPin], frozenset[str]],
                    activate: Callable[[DrawingPin, datetime], None]) -> DrawingPin:
        with self._locked():
            state, snapshot, selected = self.read(), facts(), select()
            self._check_new(state, snapshot, selected)
            if snapshot.active is None:
                raise QueueError(INVALID, "there is no active drawing to preempt", "conflict")
            check_order((selected, *snapshot.open_drawings, *state.pending), snapshot.closed, dependencies)
            activate(selected, self.now_fn())
            return selected

    def tick(self, facts: Callable[[], DrawingFacts], dependencies: Callable[[DrawingPin], frozenset[str]],
             activate: Callable[[DrawingPin, datetime], None], exhausted: Callable[[], TickDecision],
             *, expected: DrawingPin | None = None) -> TickDecision:
        with self._locked():
            state, snapshot = self.read(), facts()
            if expected is not None and (not state.pending or state.pending[0] != expected):
                raise QueueError(INVALID, "pending head changed during stage confirmation", "conflict")
            known = {item.drawing_id: item for item in snapshot.open_drawings} | dict(snapshot.closed)
            pending = []
            for item in state.pending:
                previous = known.get(item.drawing_id)
                if previous is None:
                    pending.append(item)
                elif (item.revision, item.drawing_hash) != (previous.revision, previous.drawing_hash):
                    raise QueueError(INVALID, f"ledger and queue disagree on {item.drawing_id}", "conflict")
            if snapshot.active is not None:
                if tuple(pending) != state.pending:
                    self._write(state, tuple(pending), self.now_fn())
                return TickDecision("active", snapshot.active)
            if pending:
                check_order(pending, snapshot.closed, dependencies)
                now = self.now_fn()
                activate(pending[0], now)
                self._write(state, tuple(pending[1:]), now)
                return TickDecision("activated", pending[0])
            if state.pending:
                self._write(state, (), self.now_fn())
            return exhausted()
