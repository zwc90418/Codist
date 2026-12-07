"""Replay the disposition of a paused worker terminal from verified ledger facts."""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import PurePath
from typing import Any

from . import deferred_resume, ledger_core, ledger_time_view, supervisor_judge, supervisor_reconcile
from . import supervisor_recovery_projection as projection
from .canonical import sha256_hex
from .supervisor_judge import ResidentAttempt
from .supervisor_queue import DrawingPin
from .supervisor_recovery_projection import (
    PROPOSAL_DECIDED as PROPOSAL_DECIDED,
    PROPOSAL_PREFIX as PROPOSAL_PREFIX,
    Event as Event,
    _authorized,
    _proposal_scope,
    _task_on_drawing,
    _worker_request,
    dispatch_event as dispatch_event,
    matching_end as matching_end,
    terminal_attempt as terminal_attempt,
)

ACTION = "terminal_resume"
PROPOSE_PENDING = "propose_pending"
RESUMABLE_TERMINALS = frozenset({PROPOSE_PENDING, "failed"})
APPROVALS = frozenset({"approved", "continue"})
DENIAL = "denied"
DECISIONS = APPROVALS | {DENIAL}
SHA256 = re.compile(r"[0-9a-f]{64}")

class Disposition(StrEnum):
    PAUSED = "paused"
    DENIED = "denied"
    GRANTED = "granted"
    ALREADY_RESUMED = "already_resumed"

class TerminalDecisionError(ValueError):
    code = "E_FIELD_OUT_OF_RANGE"


def journal_append_plan(entry: Mapping[str, Any], planned: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    """Recover append stamps separately from the recorded authority decision."""
    if "append_times" not in entry:
        return planned
    stamps = entry["append_times"]
    if not isinstance(stamps, list) or len(stamps) != len(planned):
        return None
    if not all(isinstance(at, str) and ledger_time_view.is_at_or_before(plan["at"], at)
               for plan, at in zip(planned, stamps)):
        return None
    if not all(ledger_time_view.is_at_or_before(before, after) for before, after in zip(stamps, stamps[1:])):
        return None
    return [dict(plan, at=at) for plan, at in zip(planned, stamps)]


def legacy_journal_error(entry, events, planned, *, base_seq: int, head_seq: int) -> str | None:
    conflict = "adjudication journal diverges from verified record"
    if "append_times" in entry or any(isinstance(reason := plan["payload"].get("reason"), str) and reason.startswith("[op:")
                                      for plan in planned):
        return conflict
    if entry.get("state") == "pending":
        return "legacy untagged pending adjudication journal requires explicit migration or manual resolution"
    seqs = entry.get("committed_seqs")
    if (entry.get("state") != "committed" or not isinstance(seqs, list) or len(seqs) != len(planned)
            or any(type(seq) is not int or not base_seq < seq <= head_seq for seq in seqs) or len(set(seqs)) != len(seqs)):
        return conflict
    by_seq = {int(event["seq"]): event for event in events if isinstance(event, Mapping) and type(event.get("seq")) is int}
    if any((event := by_seq.get(seq)) is None or not matches_journal_event(event, plan, check_at=False)
           or event.get("at") != plan["at"] for seq, plan in zip(seqs, planned)):
        return conflict
    return None


def matches_journal_event(event: Mapping[str, Any], planned: Mapping[str, Any], *, check_at: bool = True) -> bool:
    return (event.get("type") == planned["event_type"] and (event.get("actor") or {}).get("role") == planned["actor_role"]
            and event.get("object") == planned["object"] and event.get("payload") == planned["payload"]
            and (not check_at or ledger_time_view.same_instant(event.get("at"), planned["at"])))


def journal_event_hits(events: Sequence[dict[str, Any]], planned: list[dict[str, Any]], *, base_seq: int, head_seq: int):
    """Match a durable prefix of the tagged plan and predict seqs for the rest."""
    tail = [event for event in events if event["seq"] > base_seq]
    hits = []
    pos = 0
    missing = False
    for plan in planned:
        hit = None
        for index in range(pos, len(tail)):
            if matches_journal_event(tail[index], plan, check_at=False):
                hit = tail[index]
                pos = index + 1
                break
        if hit is None:
            missing = True
            head_seq += 1
            hits.append((plan, None, head_seq))
        elif missing or not matches_journal_event(hit, plan):
            return None
        else:
            hits.append((plan, hit, hit["seq"]))
    return hits


def stamp_journal_plan(entry: dict[str, Any], hits, at: datetime) -> dict[str, Any] | None:
    """Defer missing writes until the original plan is due, preserving landed stamps."""
    if any(event is None and not ledger_time_view.is_at_or_before(plan["at"], at)
           for plan, (_, event, _) in zip(entry["planned"], hits, strict=True)):
        return None
    stamp = ledger_time_view.format_effective_at(at)
    return {**entry, "append_times": [event["at"] if event is not None else stamp for _, event, _ in hits]}


@dataclass(frozen=True, slots=True)
class TerminalDisposition:
    state: Disposition
    proposal_id: str | None = None
    next_action: str | None = None
    decision: str | None = None

    @property
    def approved(self) -> bool:
        return self.state == Disposition.GRANTED or self.decision in APPROVALS


def terminal_proposal_id(dispatch_id: str, run_id: str, ended_seq: int, drawing_id: str, revision: int, task_id: str) -> str:
    try:
        return projection.terminal_proposal_id(dispatch_id, run_id, ended_seq, drawing_id, revision, task_id)
    except projection.ProjectionError as exc:
        raise TerminalDecisionError(str(exc)) from exc


def terminal_causal_seqs(events: Sequence[Event], target: str, observed_at: datetime | None = None) -> set[int]:
    try:
        return projection.terminal_causal_seqs(events, target, observed_at=observed_at)
    except projection.ProjectionError as exc:
        raise TerminalDecisionError(str(exc)) from exc


def terminal_commit_time(events: Sequence[Event], observed_at: datetime, target: str | None = None) -> datetime:
    try:
        return projection.commit_time(events, observed_at, target)
    except projection.ProjectionError as exc:
        raise TerminalDecisionError(str(exc)) from exc


def aware_events_up_to(events: Sequence[Event], at: datetime | None) -> list[dict[str, Any]]:
    try:
        return projection.aware_events_up_to(events, at)
    except projection.ProjectionError as exc:
        raise TerminalDecisionError(str(exc)) from exc


def _envelope_inbox_dir(envelope_path: object, run_id: str) -> str | None:
    if type(envelope_path) is not str or not envelope_path or envelope_path != envelope_path.strip() or envelope_path.startswith("~") or any(ch in envelope_path for ch in ("\r", "\n", "\0")):
        return None
    inbox_dir, sep, filename = envelope_path.rpartition("/")
    if not sep or filename != f"{run_id}.done.json":
        return None
    try:
        return supervisor_reconcile.validate_rel_posix_dir(inbox_dir, "/envelope_path")
    except supervisor_reconcile.ReconcileError:
        return None


def fold_terminal_disposition(events: Sequence[Event], *, requested: Event, ended: Event, pin: DrawingPin | None) -> TerminalDisposition:
    """Fold the verified sequence, binding the request, start and end to one drawing activation."""
    paused = TerminalDisposition(Disposition.PAUSED)
    request, terminal = requested["payload"], ended["payload"]
    dispatch_id, target = request["dispatch_id"], request["target"]
    drawing_id, _, task_id = target.partition("/")
    excerpt = terminal["excerpt"]
    if (pin is None or pin.drawing_id != drawing_id or not _worker_request(requested, target) or request.get("task_id", task_id) != task_id
            or request.get("drawing_id", drawing_id) != drawing_id or ended["type"] != ledger_core.DISPATCH_ENDED or not _authorized(ended)
            or terminal["dispatch_id"] != dispatch_id or terminal.get("task_id", task_id) != task_id
            or not isinstance(excerpt.get("terminal_state"), str) or excerpt.get("terminal_state") not in RESUMABLE_TERMINALS):
        return paused
    run_id = request["runner"].get("run_id")
    try:
        proposal_id = terminal_proposal_id(dispatch_id, run_id, ended["seq"], drawing_id, pin.revision, task_id)
    except TerminalDecisionError:
        return paused
    digest = excerpt.get("envelope_sha256")
    if _envelope_inbox_dir(excerpt.get("envelope_path"), run_id) is None or not isinstance(digest, str) or not SHA256.fullmatch(digest):
        return paused

    context, expected_pin = deferred_resume.DrawingContext(), {"id": drawing_id, "rev": pin.revision}
    selected, preemptors, found_request, found_start, found_end, decision = None, set(), False, False, False, None
    for row in events:
        kind, body, seq = row["type"], row["payload"], row["seq"]
        if not _authorized(row):
            continue
        if kind.startswith("drawing."):
            before = context.active_registration()[0]
            activated = context.record(dict(row))
            after = context.active_registration()[0]
            if found_request and ((activated and activated["id"] == drawing_id and activated != expected_pin)
                                  or (kind in ("drawing.closed", "drawing.reopened") and body["drawing_id"] == drawing_id)):
                return paused
            if kind == "drawing.closed":
                preemptors.discard(body["drawing_id"])
            if found_request and after != before and after and after["id"] != drawing_id:
                preemptors.add(after["id"])
        if kind == "task.activated" and _task_on_drawing(row, context, drawing_id, pin.revision):
            if found_request:
                return paused
            selected = body["task_id"]
        if row == requested:
            found_request = context.active_registration()[0] == expected_pin and selected == task_id
            continue
        if not found_request:
            continue
        on_drawing = not preemptors and context.active_registration()[0] == expected_pin
        if _worker_request(row, target):
            if (found_end and on_drawing and decision in APPROVALS and body["dispatch_id"] != dispatch_id
                    and not open_dispatch_signal(terminal_signal_history([fact for fact in events if fact["seq"] < seq], requested=requested, ended=ended), requested)):
                return TerminalDisposition(Disposition.ALREADY_RESUMED, proposal_id)
            return TerminalDisposition(Disposition.DENIED if decision is not None else Disposition.PAUSED, proposal_id if found_end else None)
        if kind == ledger_core.DISPATCH_STARTED and body["dispatch_id"] == dispatch_id:
            if body.get("runner", {}).get("run_id") != run_id:
                return paused
            found_start = True
        if row == ended:
            found_end = found_start and on_drawing
        if found_end and on_drawing and kind == PROPOSAL_DECIDED and body["proposal_id"] == proposal_id:
            recorded = body["decision"] if body["decision"] in DECISIONS and (row["object"].get("kind"), row["object"].get("id")) == ("proposal", proposal_id) else DENIAL
            decision = recorded if decision is None or decision == recorded else DENIAL

    if not found_end or preemptors or context.active_registration()[0] != expected_pin:
        return paused
    if decision in APPROVALS and not open_dispatch_signal(terminal_signal_history(events, requested=requested, ended=ended), requested):
        return TerminalDisposition(Disposition.GRANTED, proposal_id, "dispatch")
    return TerminalDisposition(Disposition.DENIED if decision == DENIAL else Disposition.PAUSED, proposal_id, decision=decision)


def terminal_envelope_coordinates(events: Sequence[Event], target: str) -> tuple[supervisor_reconcile.InflightMeta, Event]:
    attempt = terminal_attempt(events, target)
    if attempt is None or (ended := matching_end(events, attempt.request)) is None:
        raise TerminalDecisionError("no resident terminal envelope")
    request = attempt.request["payload"]
    run_id = supervisor_reconcile.validate_safe_token(request["runner"].get("run_id"), "/run_id")
    excerpt = ended["payload"].get("excerpt")
    inbox_dir = _envelope_inbox_dir(excerpt.get("envelope_path") if isinstance(excerpt, Mapping) else None, run_id)
    if inbox_dir is None:
        raise TerminalDecisionError("invalid terminal envelope path")
    default_inbox = "/".join(supervisor_reconcile.inbox_rel_parts(None))
    return supervisor_reconcile.InflightMeta(request["dispatch_id"], run_id, inbox_dir=None if inbox_dir == default_inbox else inbox_dir), ended

def validate_terminal_envelope(meta: supervisor_reconcile.InflightMeta, ended: Event, snapshot: supervisor_reconcile.EnvelopeSnapshot | None) -> None:
    excerpt = ended["payload"]["excerpt"]
    if snapshot is None or (snapshot.path, sha256_hex(snapshot.raw_bytes)) != (excerpt["envelope_path"], excerpt["envelope_sha256"]):
        raise TerminalDecisionError("terminal envelope is missing or its path or bytes changed")
    if (file_id := excerpt.get("envelope_file_id")) is not None:
        if not isinstance(file_id, Sequence) or isinstance(file_id, (str, bytes, bytearray, memoryview)) or len(file_id) != 2 or any(type(part) is not int for part in file_id):
            raise TerminalDecisionError("terminal envelope file identity must contain two integers")
        if tuple(file_id) != snapshot.file_id:
            raise TerminalDecisionError("terminal envelope was replaced")
    envelope = supervisor_reconcile.parse_done_envelope(snapshot.raw_bytes, expected_dispatch_id=meta.dispatch_id, expected_run_id=meta.run_id, path=snapshot.path)
    state = envelope.get("terminal_state")
    if not isinstance(state, str) or state not in RESUMABLE_TERMINALS or state != excerpt.get("terminal_state"):
        raise TerminalDecisionError("terminal envelope does not match a resumable ledger terminal state")

def paused_disposition(events: Sequence[Event], requested: Event, ended: Event | None, pin: DrawingPin | None) -> TerminalDisposition | None:
    return fold_terminal_disposition(events, requested=requested, ended=ended, pin=pin) if ended and isinstance(ended["payload"]["excerpt"].get("terminal_state"), str) and ended["payload"]["excerpt"].get("terminal_state") in RESUMABLE_TERMINALS else None

def resumed_ledger_head(raw: Sequence[Event], visible: Sequence[Event], *, at: datetime, target: str, pin: DrawingPin | None) -> str | None:
    """Return the physical ledger head when events after `at` do not alter the resumed terminal."""
    if not raw: return None
    if list(raw) == list(visible): return raw[-1]["hash"]
    try:
        if aware_events_up_to(raw, at) != list(visible): return None
    except TerminalDecisionError:
        return None
    vis_att, raw_att = terminal_attempt(visible, target), terminal_attempt(raw, target)
    if vis_att is None or raw_att is None or pin is None or raw_att.pin != pin or raw_att.request != vis_att.request or supervisor_reconcile.fold_dispatch_states(raw).in_flight:
        return None
    disp = paused_disposition(raw, raw_att.request, matching_end(raw, raw_att.request), pin)
    return raw[-1]["hash"] if disp is not None and disp.next_action == "dispatch" else None

def is_terminal_successor(events: Sequence[Event], *, requested: Event, pin: DrawingPin) -> bool:
    """Recognize the already-issued successor even if it never recorded a start or end."""
    target = requested["payload"]["target"]
    prior = next((row for row in reversed(events) if row["seq"] < requested["seq"] and _worker_request(row, target)), None)
    if prior is None or (ended := matching_end(events, prior)) is None or ended["seq"] >= requested["seq"]:
        return False
    return fold_terminal_disposition([row for row in events if row["seq"] <= requested["seq"]], requested=prior, ended=ended, pin=pin).state == Disposition.ALREADY_RESUMED

def _terminal_proposals(events: Sequence[Event], requested: Event, ended: Event) -> Iterator[tuple[Event, bool]]:
    request = requested["payload"]
    dispatch_id, target, run_id = request["dispatch_id"], request["target"], request["runner"].get("run_id")
    started = next((row for row in events if row["type"] == ledger_core.DISPATCH_STARTED and _authorized(row) and row["payload"].get("dispatch_id") == dispatch_id
                    and row["payload"].get("runner", {}).get("run_id") == run_id and requested["seq"] < row["seq"] < ended["seq"]), None)
    decided = {row["payload"].get("proposal_id") for row in events if row["seq"] < ended["seq"] and row["type"] == PROPOSAL_DECIDED and _authorized(row)}
    for row in events:
        if row["type"] != "proposal.raised" or not requested["seq"] < row["seq"] < ended["seq"]:
            continue
        pid = row["payload"].get("proposal_id")
        if pid in decided or (scope := _proposal_scope(row, target)) is None:
            continue
        if scope is True and _authorized(row) and isinstance(pid, str) and pid and row["payload"].get("kind") in ("repair", "fix-only"):
            continue
        obj = row.get("object")
        linked = (started is not None and started["seq"] < row["seq"] < ended["seq"] and scope is True and _authorized(row) and isinstance(pid, str) and bool(pid)
                  and isinstance(obj, Mapping) and (obj.get("kind"), obj.get("id")) == ("proposal", pid) and row["payload"].get("kind") == "continue")
        yield row, linked


def terminal_signal_history(events: Sequence[Event], *, requested: Event, ended: Event) -> list[Event]:
    """Consume only one unambiguously scoped proposal ID from the terminal's interval."""
    candidates = list(_terminal_proposals(events, requested, ended))
    if len(candidates) == 1 and candidates[0][1]:
        return [row for row in events if row["seq"] != candidates[0][0]["seq"]]
    return list(events)


def open_dispatch_signal(events: Sequence[Event], requested: Event) -> str | None: return dispatch_wake_signal(events, requested)[0]


def dispatch_wake_signal(events: Sequence[Event], requested: Event, disposition: TerminalDisposition | None = None) -> tuple[str | None, str | None]:
    """Supply the drawing implicit in a fully qualified task before applying the base rule."""
    target = requested["payload"]["target"]
    drawing_id, _ = target.split("/")
    after = requested["seq"]
    scoped_events = [({**row, "payload": {**body, "drawing_id": drawing_id}}
                      if row["seq"] > after and row["type"] == "proposal.raised" and (body := row["payload"]).get("task_id") == target and body.get("drawing_id") in (None, "")
                      else row) for row in events]
    trigger = supervisor_judge.open_dispatch_signal(scoped_events, after, target)
    if trigger != PROPOSE_PENDING or disposition is None:
        return trigger, None
    if not disposition.approved:
        return trigger, disposition.proposal_id

    decided = {row["payload"].get("proposal_id") for row in scoped_events if row["type"] == PROPOSAL_DECIDED and _authorized(row)}
    for row in scoped_events:
        if (row["type"] == "proposal.raised" and row["payload"].get("proposal_id") not in decided
                and supervisor_judge.open_dispatch_signal((row,), after, target) == PROPOSE_PENDING):
            return trigger, row["payload"]["proposal_id"]
    return trigger, None


def terminal_decision_payload(events: Sequence[Event], *, requested: Event, ended: Event | None, pin: DrawingPin, proposal_id: str | None,
                              decision: str | None, reason: str, evidence: set[tuple[str, str]], capability_ref: str | None = None) -> dict[str, str]:
    """Validate a one-time ruling while the caller holds the lease and ledger lock."""
    if not isinstance(decision, str) or decision not in DECISIONS:
        raise TerminalDecisionError("terminal decision must be approved, continue or denied")
    if ended is None or proposal_id is None:
        raise TerminalDecisionError("ruling requires a bound paused terminal")
    if any(supervisor_judge._parse_iso_aware(row.get("at")) is None for row in events):
        raise TerminalDecisionError("ledger event timestamp must include timezone")
    disposition = fold_terminal_disposition(events, requested=requested, ended=ended, pin=pin)
    if disposition.state != Disposition.PAUSED or disposition.decision is not None or disposition.proposal_id != proposal_id:
        raise TerminalDecisionError("proposal_id does not match an undecided paused terminal")
    excerpt = ended["payload"]["excerpt"]
    if (excerpt["envelope_path"], excerpt["envelope_sha256"]) not in evidence:
        raise TerminalDecisionError("evidence does not match the ended dispatch envelope path and sha256")
    return {"proposal_id": proposal_id, "decision": decision, "reason": reason} | ({"capability_ref": capability_ref} if capability_ref is not None else {})


def adjudication_payload(events: Sequence[Event], *, terminal: bool, attempt: ResidentAttempt | None, proposal_id: str | None,
                         decision: str | None, reason: str, default_id: str, capability_ref: str | None, evidence: set[tuple[str, str]]) -> dict[str, str]:
    """Build a ruling using the verified sequence prefix for terminal decisions."""
    if terminal:
        if attempt is None or not attempt.can_settle or attempt.state != "active" or attempt.pin is None:
            raise TerminalDecisionError("no resident terminal for the active task")
        return terminal_decision_payload(events, requested=attempt.request, ended=matching_end(events, attempt.request), pin=attempt.pin,
                                         proposal_id=proposal_id, decision=decision, reason=reason, capability_ref=capability_ref, evidence=evidence)
    if proposal_id and proposal_id.startswith(PROPOSAL_PREFIX) and SHA256.fullmatch(proposal_id[len(PROPOSAL_PREFIX):]):
        raise TerminalDecisionError("terminal proposals require terminal_resume")
    body = {"proposal_id": proposal_id or default_id, "decision": decision or "approved", "reason": reason}
    return body | ({"capability_ref": capability_ref} if capability_ref else {})


def finding_disputes(events, report_path, digest, did, fids, *, closing_verdicts):
    rpath = PurePath(report_path)
    scope = {report_path.casefold(), rpath.name.casefold(), rpath.stem.casefold(), f"code:{did}".casefold()}
    by_fold, disputed, closed = {}, set(), set()
    for item in fids: by_fold.setdefault(item.casefold(), []).append(item)
    for ev in events:
        if ev["type"] not in ("finding.disputed", "finding.adjudicated"): continue
        data = ev["payload"]; rid = data.get("review_id")
        if not (isinstance(rid := rid if isinstance(rid, str) and rid.strip() else (ev["object"].get("id") if isinstance(ev.get("object"), dict) and ev["object"].get("kind") == "review" else None), str) and rid.strip().casefold() in scope): continue
        fid = data.get("fid"); key = fid.strip() if isinstance(fid, str) else ""
        targets = (key,) if key in fids else tuple(by_fold.get(key.casefold(), ()))
        if not targets: continue
        if ev["type"] == "finding.disputed": disputed.update(targets); closed.difference_update(targets)
        elif len(targets) == 1 and data.get("report_sha256") == digest and data.get("verdict") in closing_verdicts:
            disputed.discard(targets[0]); closed.add(targets[0])
    return disputed, closed
