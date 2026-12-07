"""Pure projection of the ledger facts that determine terminal recovery."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from contextlib import suppress
from datetime import datetime
from typing import Any

from . import deferred_resume, ledger_core, supervisor_judge, supervisor_reconcile, ledger_time_view
from .canonical import content_hash
from .supervisor_judge import ResidentAttempt

PROPOSAL_PREFIX = "terminal:"
PROPOSAL_DECIDED = "proposal.decided"
Event = Mapping[str, Any]
_DRAWING_REOPENED = "drawing.reopened"


class ProjectionError(ValueError):
    """Invalid terminal identity or projection timestamp."""


def terminal_proposal_id(
    dispatch_id: str, run_id: str, ended_seq: int, drawing_id: str, revision: int, task_id: str,
) -> str:
    """Derive the proposal key from all six terminal coordinates."""
    for value, label in ((dispatch_id, "dispatch_id"), (run_id, "run_id")):
        try:
            supervisor_reconcile.validate_safe_token(value, f"/{label}")
        except supervisor_reconcile.ReconcileError as exc:
            raise ProjectionError(f"invalid {label}") from exc
    if (
        type(ended_seq) is not int or ended_seq < 1
        or type(revision) is not int or revision < 1
        or not isinstance(drawing_id, str) or not re.fullmatch(r"DRW-[0-9]+", drawing_id)
        or not isinstance(task_id, str) or not re.fullmatch(r"T[0-9]+", task_id)
    ):
        raise ProjectionError("invalid end sequence, drawing, revision or task")
    return PROPOSAL_PREFIX + content_hash([dispatch_id, run_id, ended_seq, drawing_id, revision, task_id])


def _authorized(row: Event) -> bool:
    return row["actor"]["role"] in ledger_core.allowed_roles(row["type"])


def _worker_request(row: Event, target: str) -> bool:
    return (row["type"] == ledger_core.DISPATCH_REQUESTED and _authorized(row)
            and row["payload"]["kind"] == "worker" and row["payload"]["target"] == target)


def _task_registration_on_drawing(
    row: Event, context: deferred_resume.DrawingContext, drawing_id: str, revision: int | None,
) -> deferred_resume.TaskRegistration | None:
    scope = context.task_registration(row["object"], row["payload"])
    if scope and (scope.registration["drawing_id"], scope.registration["revision"]) == (drawing_id, revision):
        return scope
    return None


def _task_on_drawing(row: Event, context: deferred_resume.DrawingContext, drawing_id: str, revision: int | None) -> bool:
    return _task_registration_on_drawing(row, context, drawing_id, revision) is not None


def dispatch_event(events: Sequence[Event], kind: str, dispatch_id: str) -> Event | None:
    return next((row for row in reversed(events) if row["type"] == kind
                 and row["payload"]["dispatch_id"] == dispatch_id and _authorized(row)), None)


def matching_end(events: Sequence[Event], requested: Event) -> Event | None:
    return dispatch_event(events, ledger_core.DISPATCH_ENDED, requested["payload"]["dispatch_id"])


def terminal_attempt(events: Sequence[Event], target: str) -> ResidentAttempt | None:
    attempt = supervisor_judge.resident_attempts(events)[1].get(target)
    return attempt if attempt and attempt.can_settle and attempt.state == "active" and attempt.pin else None


def _anchor_seq(history: Sequence[Event]) -> int:
    return history[-1]["seq"]


def _causal_scope_seqs(
    events: Sequence[Event], drawing_id: str, revision: int | None, task_id: str, req_seq: int,
) -> set[int]:
    ctx = deferred_resume.DrawingContext()
    regs: dict[tuple[str, int], list[int]] = {}
    states: dict[str, list[Event]] = {}
    anchors: dict[str, list[Event]] = {}
    included_state_counts: dict[str, int] = {}
    projected_anchor_counts: dict[str, int] = {}
    acts: dict[str, tuple[int, int | None]] = {}
    activation_reg_seqs: dict[int, int] = {}
    visible_acts: dict[str, int] = {}
    preemptors: set[str] = set()
    causal: set[int] = set()
    task_history: set[int] = set()
    selection: set[int] = set()
    selection_exclusions: set[int] = set()
    negative_bindings: set[int] = set()

    def binding_seqs(row: Event, scope: deferred_resume.TaskRegistration | None, *, bare: bool) -> set[int]:
        """Capture the facts that let this task event resolve the same way during replay."""
        binding = {scope.registration_seq} if scope else set()
        activation_seq = scope.activation_seq if scope else None
        active = ctx.active_registration()[0] if bare else None
        if active:
            # Even an unresolved bare task can depend on which drawing is active.
            activation_seq = acts[active["id"]][0]
        if activation_seq is not None:
            binding.update((activation_seq, activation_reg_seqs[activation_seq]))
        if bare:
            # Preserve closed preemptors and the open state of the binding drawing.
            owners = [d for d, seq in visible_acts.items() if activation_seq is None or seq > activation_seq]
            if active:
                owners.append(active["id"])
            for owner in owners:
                history = [*anchors.get(owner, ()), *states.get(owner, ())]
                if history:
                    binding.add(_anchor_seq(history))
        if binding:
            binding.add(row["seq"])
        return binding

    def include(d: str, r: int | None = None) -> None:
        if r is not None:
            causal.update(regs.get((d, r), ()))
        elif d in acts:
            activation_seq, activated_rev = acts[d]
            causal.add(activation_seq)
            if activated_rev is not None:
                causal.update(regs.get((d, activated_rev), ()))
        if current := states.get(d):
            causal.update(row["seq"] for row in current[included_state_counts.get(d, 0):])
            included_state_counts[d] = len(current)
        elif (history := anchors.get(d)) and len(history) != projected_anchor_counts.get(d):
            projected_anchor_counts[d] = len(history)
            causal.add(_anchor_seq(history))

    for row in events:
        kind, body, seq = row.get("type", ""), row.get("payload") or {}, row["seq"]
        if seq == req_seq:
            if (active := ctx.active_registration()[0]) and active["id"] != drawing_id:
                preemptors.add(active["id"])
            include(drawing_id)
            causal.update(task_history, selection, selection_exclusions, negative_bindings)
            target_activation = acts.get(drawing_id, (req_seq, None))[0]
            for owner in (d for d, (activation_seq, _) in acts.items() if activation_seq > target_activation):
                include(owner)
        elif kind == "drawing.validated" and isinstance(d := body.get("drawing_id"), str) and type(r := body.get("revision")) is int:
            regs.setdefault((d, r), []).append(seq)
            ctx.record(dict(row))
        elif kind == "drawing.activated" and isinstance(drw := body.get("drawing"), Mapping) and isinstance(d := drw.get("id"), str):
            r = drw.get("rev")
            activated = ctx.record(dict(row)) if type(r) is int else None
            if activated is not None:
                acts[d] = (seq, r)
                activation_reg_seqs[seq] = regs[d, r][-1]
                visible_acts[d] = seq
            if activated is not None and (previous := states.pop(d, None)) is not None:
                anchors.setdefault(d, []).extend(previous)
                included_state_counts.pop(d, None)
            if seq > req_seq and (d == drawing_id or activated is not None):
                if d != drawing_id:
                    preemptors.add(d)
                causal.add(seq)
                include(d, r)
        elif kind in ("drawing.closed", _DRAWING_REOPENED) and isinstance(d := body.get("drawing_id"), str):
            before = ctx.active_registration()[0]
            ctx.record(dict(row))
            states.setdefault(d, []).append(row)
            if seq > req_seq and (d == drawing_id or d in preemptors or ctx.active_registration()[0] != before):
                if d != drawing_id:
                    preemptors.add(d)
                include(d)
        elif kind.startswith("task.") and _authorized(row):
            owner = deferred_resume.lifecycle_owner(row)
            if owner not in ("", drawing_id):
                continue
            bare = owner == ""
            # The resident attempt ignores legacy skip and resume events without an owner.
            if bare and deferred_resume.is_lifecycle(kind, body):
                continue
            obj = row["object"]
            explicit_revision = obj.get("rev", obj.get("revision"))
            if explicit_revision is not None and explicit_revision != revision:
                continue
            is_selection = kind == "task.activated"
            is_target_task = body["task_id"] == task_id
            if not (is_selection or is_target_task):
                continue
            scope = ctx.task_registration(obj, body)
            if scope is None and not bare:
                continue
            on_target = scope is not None and (scope.registration["drawing_id"], scope.registration["revision"]) == (drawing_id, revision)
            binding = binding_seqs(row, scope, bare=bare)
            if seq > req_seq:
                causal.update(binding)
            elif on_target:
                if is_selection:
                    selection = binding
                    selection_exclusions.clear()
                if is_selection and is_target_task:
                    task_history.clear()
                if is_target_task:
                    task_history.update(binding)
                    negative_bindings.clear()
            else:
                # A rebound activation could overwrite the last selection, even for another task.
                if is_target_task:
                    negative_bindings.update(binding)
                if is_selection and selection:
                    selection_exclusions.update(binding)
    return causal


def terminal_causal_seqs(events: Sequence[Event], target: str, observed_at: datetime | None = None) -> set[int]:
    """Identify ledger facts that determine a task's terminal ruling."""
    if observed_at is not None and not ledger_time_view.aware(observed_at):
        raise ProjectionError("observed timestamp must include timezone")
    events = aware_events_up_to(events, observed_at)
    clean_target = target.strip()
    drawing_id, sep, task_id = clean_target.partition("/")
    if not (sep and drawing_id and task_id):
        return set()
    # Even a retired or unended request can invalidate a pending ruling.
    if (att := supervisor_judge.resident_attempts(events)[1].get(clean_target)) is None:
        return set()
    req_seq, request = att.request["seq"], att.request["payload"]
    end_ev = matching_end(events, att.request)
    end_seq = end_ev["seq"] if end_ev is not None else -1
    revision = att.pin.revision if att.pin and att.pin.drawing_id == drawing_id else None
    scope_seqs = _causal_scope_seqs(events, drawing_id, revision, task_id, req_seq)
    proposals = [row for row in events if row["type"] == "proposal.raised" and req_seq < row["seq"] <= end_seq
                 and _proposal_scope(row, clean_target) is not None]
    pids = {pid for row in proposals if isinstance(pid := row["payload"].get("proposal_id"), str) and pid}
    if revision is not None and end_ev is not None:
        with suppress(ProjectionError):
            pids.add(terminal_proposal_id(request["dispatch_id"], request["runner"].get("run_id"), end_seq, drawing_id, revision, task_id))
    return scope_seqs | {row["seq"] for row in proposals} | {
        row["seq"] for row in events
        if ((kind := row.get("type", "")).startswith("dispatch.") and row["seq"] >= req_seq and row["payload"].get("dispatch_id") == request["dispatch_id"])
        or (kind == PROPOSAL_DECIDED and (row.get("payload") or {}).get("proposal_id") in pids)}


def same_task_write(row: Event, target: str, revision: int | None, review_id: str | None) -> bool:
    obj = row["object"]
    return obj.get("id") == target and obj.get("rev") == revision and row["payload"].get("review_id") == review_id


def terminal_suffix_conflicts(events: Sequence[Event], visible: Sequence[Event], target: str) -> bool:
    """Use physical facts only to veto a ruling based on a stale prefix."""
    if not events or (visible and max(row["seq"] for row in events) <= visible[-1]["seq"]):
        return False
    causal = terminal_causal_seqs(events, target)
    physical = supervisor_judge.resident_attempts(events)[1].get(target)
    observed = supervisor_judge.resident_attempts(visible)[1].get(target)
    physical_seq = physical.request["seq"] if physical else None
    observed_seq = observed.request["seq"] if observed else None
    state, _ = ledger_time_view.classify_suffix(events, list(visible), relevant=lambda row: row["seq"] in causal)
    return physical_seq != observed_seq or state == "conflict"


def commit_time(events: Sequence[Event], observed_at: datetime, target: str | None = None) -> datetime:
    """Validate the observation without advancing it to a future ledger fact."""
    if not ledger_time_view.aware(observed_at):
        raise ProjectionError("observed timestamp must include timezone")
    aware_events_up_to(events, observed_at)
    return observed_at


def aware_events_up_to(events: Sequence[Event], at: datetime | None) -> list[dict[str, Any]]:
    """Return the continuous ledger prefix visible at the observation time."""
    if at is not None and not ledger_time_view.aware(at):
        raise ProjectionError("cutoff timestamp must include timezone")
    try:
        return ledger_time_view.visible_prefix(events, at)
    except ValueError as exc:
        raise ProjectionError(str(exc)) from exc


def _proposal_scope(row: Event, target: str) -> bool | None:
    """True binds to the target, False is ambiguous, and None belongs elsewhere."""
    drawing_id, task_id = target.split("/")
    body = row["payload"]
    owner, task = body.get("drawing_id"), body.get("task_id")
    if task == target: return owner in (None, "", drawing_id)
    return (owner == drawing_id and task == task_id) if owner in (None, "", drawing_id) and task in (None, "", task_id) else None
