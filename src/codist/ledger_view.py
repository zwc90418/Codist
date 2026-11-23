"""Read-only, canonical L1/L2 projections for the CLI and dispatch."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from . import arch_impact, dispatch, drawing_checks, drawing_inputs, flow_model, impact_points
from . import ledger_core, ledger_store, plan_model, review_debt
from .canonical import canonical_bytes


TIERS = (1, 2)
_TASK_TARGETS = {row.authority: row.target for row in flow_model.TRANSITIONS
                 if row.authority.startswith("task.") and row.authority != "task.unblocked"}


class ViewInputError(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        self.code = code
        super().__init__(detail)


def _moment(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed.utcoffset() is not None else None


def _unexpired(item: Mapping[str, Any], now: datetime) -> bool:
    expires = _moment(item.get("expires_at"))
    return expires is not None and now < expires


def _active_registration(activations: dict, registrations: dict, closures: dict) -> tuple[dict | None, dict, int]:
    for drawing_id in reversed(activations):
        lifecycle = drawing_checks.reopen_state({"drawing_id": drawing_id}, closures.get(drawing_id))
        if not lifecycle.closed or lifecycle.reopened:
            identity, seq = activations[drawing_id]
            return identity, registrations[drawing_id, identity["rev"]], seq
    return None, {}, 0


def _drawing(events: list[dict]) -> tuple[dict | None, dict, int, dict[int, dict | None]]:
    registrations, activations, closures, task_fact_drawings = {}, {}, {}, {}
    for event in events:
        payload = event["payload"]
        if event["type"] == "drawing.validated":
            registrations[payload["drawing_id"], payload["revision"]] = payload
        elif event["type"] == ledger_core.DRAWING_ACTIVATED:
            identity = payload["drawing"]
            drawing_id = identity["id"]
            key = (drawing_id, identity["rev"])
            if key in registrations:
                activations.pop(drawing_id, None)
                activations[drawing_id] = (identity, event["seq"])
        elif event["type"] in {"drawing.closed", "drawing.reopened"}:
            closures.setdefault(payload["drawing_id"], []).append(event)
        elif event["type"] in {ledger_core.GRANT_RECORDED, ledger_core.REVIEW_WAIVED}:
            obj = payload["object"]
            if obj["kind"] == "task" and "/" not in obj["id"]:
                task_fact_drawings[event["seq"]] = _active_registration(activations, registrations, closures)[0]
    return (*_active_registration(activations, registrations, closures), task_fact_drawings)


def _contract(root: Path, drawing: dict, registration: dict) -> dict:
    drawing_id, revision = drawing["id"], drawing["rev"]
    current = drawing_inputs.read_repo_drawing(root, drawing_id)
    if current is None or current.get("revision") != revision:
        current = drawing_inputs._read_historical_block(root, drawing_id, revision)
    if (current is None or current.get("drawing_id") != drawing_id
            or not drawing_inputs._block_authentic(current, [registration])):
        raise ValueError(f"cannot verify registered drawing {drawing_id} rev{revision}")
    return current


def _task_snapshot(events: list[dict], drawing: dict | None, activated: int) -> tuple[str | None, dict, dict, dict]:
    if drawing is None:
        return None, {}, {}, {}
    drawing_id = drawing["id"]
    selected, event_drawing = None, None
    states, blocks, recovered, requests, revisions = {}, {}, {}, {}, {}
    for event in events:
        kind, payload = event["type"], event["payload"]
        if kind == ledger_core.DRAWING_ACTIVATED:
            event_drawing = payload["drawing"]
            revisions[event_drawing["id"]] = event_drawing["rev"]
        if kind == ledger_core.DISPATCH_REQUESTED and event["seq"] > activated:
            requests[payload["dispatch_id"]] = _task_ref(payload["target"])
        if kind == "review.requested":
            obj = event["object"]
            if obj["kind"] == "task":
                ref = _task_ref(obj.get("id"), event_drawing and event_drawing["id"])
                if not _task_revision_matches(obj, drawing, revisions):
                    continue
            else:
                ref = requests.get(payload["dispatch_id"])
                if obj["kind"] == "drawing" and not _task_revision_matches(obj, drawing, revisions):
                    continue
            if ref and ref[0] == drawing_id and states.get(ref[1]) == flow_model.COMPLETED:
                states[ref[1]], = flow_model.next_states(flow_model.COMPLETED, kind)
            continue
        if kind not in _TASK_TARGETS and kind not in {"task.unblocked", "task.resumed"}:
            continue
        obj = event["object"]
        explicit = _task_ref(obj.get("id")) if obj["kind"] == "task" else None
        contextual_owner = obj.get("id") if obj["kind"] == "drawing" else event_drawing and event_drawing["id"]
        owner = payload.get("drawing_id") or (explicit[0] if explicit else contextual_owner)
        task_id = payload["task_id"]
        if owner != drawing_id or (explicit is not None and explicit != (drawing_id, task_id)):
            continue
        if not _task_revision_matches(obj, drawing, revisions):
            continue
        if kind == "task.unblocked":
            state = payload["to"]
            if state not in flow_model.next_states(flow_model.BLOCKED, kind):
                continue
            recovered[task_id] = event["seq"]
        elif kind == "task.resumed":
            state = flow_model.PENDING
            recovered[task_id] = event["seq"]
        else:
            state = _TASK_TARGETS[kind]
            if state == flow_model.COMPLETED:
                recovered[task_id] = event["seq"]
        states[task_id] = state
        if kind == "task.blocked":
            blocks[task_id] = payload["code"]
        else:
            blocks.pop(task_id, None)
        if kind in {"task.activated", "task.repairing"} or (kind == "task.unblocked" and state == flow_model.CURRENT):
            selected = task_id
    if states.get(selected) in flow_model.TERMINAL_STATES | {flow_model.PENDING}:
        selected = None
    return selected, states, blocks, recovered


def _task_revision_matches(obj: dict, drawing: dict, revisions: dict[str, int]) -> bool:
    if obj["kind"] == "drawing" and obj.get("id") != drawing["id"]:
        return False
    revision = obj.get("rev", obj.get("revision")) if obj["kind"] in {"task", "drawing"} else None
    if revision is None:
        revision = revisions.get(drawing["id"])
    return type(revision) is int and revision == drawing["rev"]


def _task_ref(target: object, drawing_id: str | None = None) -> tuple[str, str] | None:
    if not isinstance(target, str):
        return None
    try:
        _, normalized = dispatch._dispatch_target(target)
    except dispatch.DispatchError:
        return None
    return plan_model.split_ref(normalized, drawing_id)


def _dispatches(events: list[dict], target: tuple[str, str] | None, activated: int,
                recovered: int) -> tuple[str | None, int, dict | None]:
    if target is None:
        return None, 0, None
    requests = set()
    stage, started, ended = None, {}, {}
    for event in events:
        kind, payload = event["type"], event["payload"]
        if kind == ledger_core.DISPATCH_REQUESTED and event["seq"] > activated and _task_ref(payload["target"]) == target:
            requests.add(payload["dispatch_id"])
            stage = payload.get("stage")
        elif payload.get("dispatch_id") in requests:
            if kind == ledger_core.DISPATCH_STARTED:
                started[payload["dispatch_id"]] = event["seq"]
            elif kind == ledger_core.DISPATCH_ENDED:
                ended[payload["dispatch_id"]] = payload
    latest = next((ended[dispatch_id] for dispatch_id in reversed(started)
                   if dispatch_id in ended and started[dispatch_id] > recovered), None)
    return stage, len(started), latest


def _scope_matches(scope: Mapping[str, Any], drawing: dict | None, task: str | None) -> bool:
    return (drawing is not None and scope.get("drawing_id") == drawing["id"]
            and scope.get("revision", drawing["rev"]) == drawing["rev"]
            and ("task_id" not in scope or scope["task_id"] == task))


def _object_matches(identity: dict, drawing: dict | None, task: str | None, pins: dict, milestone: str | None,
                    ac_refs: frozenset[str], plan_revision: int | None, fact_drawing: dict | None) -> bool:
    kind, object_id = identity["kind"], identity["id"]
    revision = identity.get("rev", identity.get("revision"))
    if kind == "drawing":
        return drawing is not None and (object_id, revision) == (drawing["id"], drawing["rev"])
    if kind == "task":
        return drawing is not None and task is not None and revision == drawing["rev"] and (
            object_id == plan_model.qualified(drawing["id"], task) or (object_id == task and fact_drawing == drawing))
    if kind == "milestone":
        return plan_revision is not None and revision == plan_revision and object_id in {milestone, "PLAN", "MILESTONES"}
    if kind == "ac":
        return object_id in ac_refs and revision == pins.get("prd", {}).get("rev")
    if kind == "arch":
        pin = pins.get("arch", {})
        return (object_id, revision) == (pin.get("arch_id"), pin.get("revision"))
    pin = pins.get("prd", {})
    return kind == "prd" and (object_id, revision) == (pin.get("id"), pin.get("rev"))


def _plan_revision(events: list[dict], pins: dict) -> int | None:
    prd = pins.get("prd", {})
    arch = pins.get("arch")
    plan_arch = {"id": arch["arch_id"], "rev": arch["revision"], "hash": arch["hash"]} if arch else None
    for event in reversed(events):
        if event["type"] != "milestones.confirmed":
            continue
        obj, payload = event["object"], event["payload"]
        revision = obj.get("rev")
        if (obj["kind"] == "milestone" and obj.get("id") == "PLAN" and type(revision) is int and revision > 0
                and (payload["prd_id"], payload["prd_rev"]) == (prd.get("id"), prd.get("rev"))
                and payload.get("arch") == plan_arch):
            return revision
    return None


def _governance(events: list[dict], now: datetime, drawing: dict | None, task: str | None,
                pins: dict, milestone: str | None, ac_refs: frozenset[str],
                task_fact_drawings: dict[int, dict | None]) -> dict[str, list[dict]]:
    overrides, grants, records, notes = {}, {}, {}, {}
    revoked_refs, revoked_seqs = {}, {}
    target = plan_model.qualified(drawing["id"], task) if drawing and task else None
    plan_revision = _plan_revision(events, pins)
    relevant_waivers = []
    for event in events:
        kind, payload = event["type"], event["payload"]
        if kind == "operator.override" and _scope_matches(payload["scope"], drawing, task):
            overrides[canonical_bytes(payload["scope"])] = payload
        elif kind == "grant.issued":
            grants[payload["grant_id"]] = event
        elif kind == "grant.revoked":
            grants.pop(payload["grant_id"], None)
            for ref in (payload["grant_id"], payload["capability_ref"]):
                revoked_refs[ref] = event["seq"]
            revoked_seqs[event["cause_seq"]] = event["seq"]
        elif kind in {ledger_core.GRANT_RECORDED, ledger_core.REVIEW_WAIVED}:
            identity = payload["object"]
            if _object_matches(identity, drawing, task, pins, milestone, ac_refs, plan_revision,
                               task_fact_drawings.get(event["seq"])):
                if kind == ledger_core.GRANT_RECORDED:
                    records[event["seq"]] = payload
                else:
                    relevant_waivers.append(event)
        elif kind == "review.received":
            relevant_waivers.append(event)
        elif kind == "note.recorded" and payload["affects_current"]:
            notes[event["seq"]] = {"seq": event["seq"], **payload}
        elif kind == "note.closed":
            notes.pop(payload["note_seq"], None)
    waivers = []
    for entry in ledger_core.fold_review_states(relevant_waivers).values():
        if not entry["waivers"]:
            continue
        waiver = entry["waivers"][-1]
        if _unexpired(waiver, now):
            waivers.append({"object": entry["object"], **{key: waiver[key] for key in ("reason", "expires_at", "authorization")}})
    issued = []
    if target and drawing:
        for event in grants.values():
            payload = event["payload"]
            grant = {"schema": arch_impact.GRANT_SCHEMA, **payload, "at": event["at"]}
            if (_unexpired(payload, now) and not arch_impact.validate_grant(grant)
                    and impact_points.grant_allows((grant,), task=target, drawing_id=drawing["id"], milestone=milestone)):
                issued.append(payload)
    return {
        "overrides": list(overrides.values()),
        "grants": issued
        + [item for seq, item in records.items() if _unexpired(item, now)
           and revoked_seqs.get(seq, 0) <= seq and revoked_refs.get(f"{ledger_core.GRANT_RECORDED}#{seq}", 0) <= seq],
        "waivers": waivers,
        "notes": list(notes.values()),
    }


def _debt_waivers(root: Path, now: datetime) -> list[dict]:
    document, present = review_debt._read_p2(root)
    if not present:
        return []
    if problems := review_debt.validate_p2(document):
        first = problems[0]
        raise ViewInputError(first["code"], first["message"])
    return [{"id": row["id"], "artifact": row["artifact"], "waiver": row["waiver"]}
            for row in document["items"] if review_debt.waiver_active(row, now=now.isoformat())]


def build_tier(
    root: str | Path, tier: int, *, now: datetime, max_self_review_rounds: int | None = None,
    self_review_round: int = 0, stage: str | None = None, resume_hints: Iterable[Mapping[str, Any]] = (),
) -> bytes | None:
    """Build canonical UTF-8 bytes; None means L2 must be omitted entirely.

    Pass the effective configuration limit and current round from the caller's
    runtime. Resume hints are already-derived facts from the REQ-165 provider;
    this projection does not decide when a deferred task is ready to resume.
    """
    if type(tier) is not int or tier not in TIERS:
        raise ViewInputError("E_FIELD_OUT_OF_RANGE", "tier must be 1 or 2")
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("now must be a timezone-aware datetime")
    if tier == 1 and (type(max_self_review_rounds) is not int or max_self_review_rounds < 1
                      or type(self_review_round) is not int or not 0 <= self_review_round <= max_self_review_rounds):
        raise ViewInputError("E_FIELD_OUT_OF_RANGE", "L1 needs a positive self-review limit and a current round within that limit")
    base = Path(root)
    events = [event for event in ledger_store.Ledger(base).verified_events()
              if event["actor"]["role"] in ledger_core.allowed_roles(event["type"])
              and (at := _moment(event["at"])) is not None and at <= now]
    drawing, registration, activated, task_fact_drawings = _drawing(events)
    contract = _contract(base, drawing, registration) if drawing else {}
    task, states, blocks, recovered = _task_snapshot(events, drawing, activated)
    task_contract = next((row for row in contract.get("tasks", ()) if row["task_id"] == task), {})
    target = (drawing["id"], task) if drawing and task else None
    dispatch_stage, attempts, ended = _dispatches(events, target, activated, recovered.get(task, 0))
    pins = {}
    if registration.get("prd"):
        pins["prd"] = registration["prd"]
    if arch := contract.get("architecture", {}).get("arch"):
        pins["arch"] = arch
    milestone = registration.get("milestone", contract.get("milestone"))
    failure = ended if ended and ended["outcome"] != "returned" else None
    hints = [dict(item) for item in resume_hints]
    if tier == 2:
        ac_refs = frozenset(task_contract.get("traces", {}).get("ac_refs", ()))
        special = _governance(events, now, drawing, task, pins, milestone, ac_refs, task_fact_drawings)
        special["waivers"].extend(_debt_waivers(base, now))
        special["deferred"] = hints
        if failure:
            special["last_failure"] = {key: failure[key] for key in (
                "dispatch_id", "outcome", "exit_code", "error_class", "blocked_code",
            )}
        active = {key: sorted(value, key=canonical_bytes) if isinstance(value, list) else value
                  for key, value in special.items() if value}
        return canonical_bytes(active) if active else None

    block_codes = set(blocks.values())
    if failure and failure["blocked_code"]:
        block_codes.add(failure["blocked_code"])
    current = None if task is None else {
        "id": task, "state": states[task], "goal": task_contract.get("title"), "attempt": attempts,
    }
    projection = {
        "milestone": milestone, "stage": stage if stage is not None else dispatch_stage,
        "pins": pins, "active_drawing": drawing, "current_task": current,
        "forbidden": sorted(set(contract.get("forbidden", ()))), "blocked_codes": sorted(block_codes),
        "max_self_review_rounds": max_self_review_rounds, "self_review_round": self_review_round,
    }
    if hints:
        projection["deferred"] = sorted(hints, key=canonical_bytes)
    return canonical_bytes(projection)
