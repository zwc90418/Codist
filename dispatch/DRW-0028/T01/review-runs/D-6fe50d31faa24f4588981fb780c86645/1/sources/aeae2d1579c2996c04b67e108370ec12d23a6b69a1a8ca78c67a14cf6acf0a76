"""Read-only, canonical L1/L2/L3/L4 projections for the CLI and dispatch."""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from . import agents_config, arch_impact, deferred_resume, dispatch, drawing_checks, drawing_inputs, flow_model, impact_points
from . import ledger_close, ledger_core, ledger_query, plan_model, review_debt
from .canonical import canonical_bytes, content_hash
from .ledger_query import ViewInputError, moment as _moment

TIERS, L1_MAX_BYTES = (1, 2, 3, 4), 1024
_TASK_TARGETS = {row.authority: row.target for row in flow_model.TRANSITIONS
                 if row.authority.startswith("task.") and row.authority != "task.unblocked"}
_TASK_EVENTS = _TASK_TARGETS.keys() | {"task.unblocked", "task.resumed"}
_REVIEW_REQUESTED = "review.requested"

def _unexpired(item: Mapping[str, Any], now: datetime) -> bool:
    expires = _moment(item.get("expires_at"))
    return expires is not None and now < expires

def _drawing(events: list[dict]) -> tuple[dict | None, dict, dict[int, dict | None], dict[int, dict]]:
    context = deferred_resume.DrawingContext()
    task_fact_drawings, valid_activations = {}, {}
    payload_objects = {ledger_core.GRANT_RECORDED, ledger_core.REVIEW_WAIVED}
    for event in events:
        kind, payload, seq = event["type"], event["payload"], event["seq"]
        if identity := context.record(event):
            valid_activations[seq] = identity
        elif kind in _TASK_EVENTS or kind in payload_objects or kind == _REVIEW_REQUESTED:
            obj = payload["object"] if kind in payload_objects else event["object"]
            if obj["kind"] == "task" and "/" not in obj["id"]:
                task_fact_drawings[seq] = context.active_registration()[0]
    return (*context.active_registration(), task_fact_drawings, valid_activations)

def _registered_contract(root: Path, registration: dict) -> dict:
    drawing_id, revision = registration["drawing_id"], registration["revision"]
    current = drawing_inputs.read_repo_drawing(root, drawing_id, strict_io=True)
    if current is None or current.get("revision") != revision:
        current = drawing_inputs._read_historical_block(root, drawing_id, revision)
    if (current is None or current.get("drawing_id") != drawing_id
            or not drawing_inputs._block_authentic(current, [registration])):
        raise ValueError(f"cannot verify registered drawing {drawing_id} rev{revision}")
    return current

def _task_snapshot(events: list[dict], drawing: dict | None, scopes: deferred_resume.TaskScopes,
                   task_fact_drawings: dict[int, dict | None], valid_activations: dict[int, dict]) -> tuple[str | None, dict, dict, dict]:
    if drawing is None:
        return None, {}, {}, {}
    drawing_id = drawing["id"]
    selected = None
    states, blocks, recovered, requests, ended, revisions = {}, {}, {}, {}, {}, {}
    activated_revisions = set()
    for event in events:
        kind, payload = event["type"], event["payload"]
        if identity := valid_activations.get(event["seq"]):
            revisions[identity["id"]] = identity["rev"]
            if identity["id"] == drawing_id:
                activated_revisions.add(identity["rev"])
        elif kind == ledger_core.DISPATCH_REQUESTED and activated_revisions == {drawing["rev"]}:
            if (ref := _task_ref(payload["target"])) and ref[0] == drawing_id:
                requests[payload["dispatch_id"]] = (ref, payload)
        elif kind == ledger_core.DISPATCH_ENDED and payload["dispatch_id"] in requests:
            ended[payload["dispatch_id"]] = payload
        event_drawing = task_fact_drawings.get(event["seq"])
        if kind == _REVIEW_REQUESTED:
            obj = event["object"]
            if _task_revision(obj, drawing_id, revisions) != drawing["rev"]:
                continue
            if obj["kind"] == "task":
                ref = _task_ref(obj.get("id"), event_drawing and event_drawing["id"])
            elif association := requests.get(payload["dispatch_id"]):
                ref, request = association
                _, identity_error = _dispatch_identity(request, ended.get(payload["dispatch_id"], {}), ref)
                if identity_error:
                    continue
            else:
                continue
            if (ref and ref == (drawing_id, payload.get("task_id", ref[1]))
                    and states.get(ref[1]) == flow_model.COMPLETED):
                states[ref[1]], = flow_model.next_states(flow_model.COMPLETED, kind)
            continue
        if kind not in _TASK_EVENTS:
            continue
        if deferred_resume.is_lifecycle(kind, payload) and not deferred_resume.lifecycle_owner(event):
            continue
        obj = event["object"]
        explicit = _task_ref(obj.get("id")) if obj["kind"] == "task" else None
        contextual_owner = obj.get("id") if obj["kind"] == "drawing" else event_drawing and event_drawing["id"]
        owner = payload.get("drawing_id") or (explicit[0] if explicit else contextual_owner)
        task_id = payload["task_id"]
        revision = _task_revision(obj, drawing_id, revisions)
        if coordinates := scopes.get(event["seq"]):
            if not coordinates[1]:
                continue
            registered = coordinates[0].registration
            owner, revision = registered["drawing_id"], registered["revision"]
        elif kind in deferred_resume.HINT_FACTS and (kind != "task.skipped" or flow_model.RESUME_AFTER in payload):
            continue
        if owner != drawing_id or (explicit is not None and explicit != (drawing_id, task_id)):
            continue
        if kind == "task.unblocked":
            state = payload["to"]
            if state not in flow_model.next_states(flow_model.BLOCKED, kind):
                continue
        else:
            state = _TASK_TARGETS.get(kind, flow_model.PENDING)
        if revision is not None and revision == revisions.get(drawing_id) and (
            kind in {"task.unblocked", "task.resumed"} or state in flow_model.TERMINAL_STATES | {flow_model.COMPLETED}
        ):
            recovered[task_id] = event["seq"]
        if revision != drawing["rev"]:
            continue
        states[task_id] = state
        if kind == "task.blocked":
            blocks[task_id] = payload["code"]
        else:
            blocks.pop(task_id, None)
        if kind in {"task.activated", "task.repairing"} or (kind == "task.unblocked" and state == flow_model.CURRENT):
            selected = task_id
    selected = None if states.get(selected) in flow_model.TERMINAL_STATES | {flow_model.PENDING} else selected
    return selected, states, blocks, recovered

def _task_revision(obj: dict, drawing_id: str, revisions: dict[str, int]) -> int | None:
    if obj["kind"] == "drawing" and obj.get("id") != drawing_id:
        return None
    revision = obj.get("rev", obj.get("revision")) if obj["kind"] in {"task", "drawing"} else None
    return revisions.get(drawing_id) if revision is None else revision if type(revision) is int else None

def _task_ref(target: object, drawing_id: str | None = None) -> tuple[str, str] | None:
    if not isinstance(target, str):
        return None
    try:
        _, normalized = dispatch._dispatch_target(target)
    except dispatch.DispatchError:
        return None
    return plan_model.split_ref(normalized, drawing_id)

def _dispatch_identity(request: dict, result: dict, target: tuple[str, str] | None) -> tuple[str | None, str | None]:
    keys = {payload["task_id"] for payload in (request, result) if "task_id" in payload}
    if len(keys) != 1 or (target and target[1] not in keys):
        return None, "conflicting_task_id" if keys else "missing_task_id"
    return keys.pop(), None

def _dispatches(events: list[dict], target: tuple[str, str] | None,
                recovered: int) -> tuple[str | None, int, dict | None, list[dict]]:
    histories = {kind: {} for kind in (ledger_core.DISPATCH_REQUESTED, ledger_core.DISPATCH_STARTED, ledger_core.DISPATCH_ENDED)}
    for event in events:
        if event["type"] in histories:
            histories[event["type"]][event["payload"]["dispatch_id"]] = event
    requests, started, ended = histories.values()
    stage, finished, ambiguous = None, {}, []
    for dispatch_id in requests.keys() | ended.keys():
        request = requests.get(dispatch_id)
        result = ended.get(dispatch_id)
        request_payload = request["payload"] if request else {}
        request_target = _task_ref(request_payload.get("target"), "")
        task_id, reason = _dispatch_identity(request_payload, result["payload"] if result else {}, request_target)
        if reason:
            if reason != "missing_task_id" or not request or request_target or request_payload["kind"] == "worker":
                ambiguous.extend({"seq": fact["seq"], "reason": reason} for fact in (request, result) if fact)
            continue
        if target is None or target[1] != task_id or (request_target and request_target[0] not in {"", target[0]}):
            continue
        if request and (stage is None or request["seq"] > stage[0]):
            stage = (request["seq"], request_payload.get("stage"))
        if result:
            finished[(started.get(dispatch_id) or request or result)["seq"]] = result
    success = max((order for order, result in finished.items() if result["payload"]["outcome"] == "returned"), default=0)
    visible = (result for order, result in finished.items() if order > recovered and order >= success)
    latest = max(visible, key=lambda result: result["seq"], default=None)
    return stage[1] if stage else None, len(finished), latest and latest["payload"], ambiguous

def _review_history(events: list[dict], task: str | None) -> tuple[int, list[dict]]:
    reviews = [event for event in events if event["type"] == _REVIEW_REQUESTED]
    rounds = sum(task is not None and event["payload"].get("task_id") == task for event in reviews)
    ambiguous = [{"seq": event["seq"], "reason": "missing_task_id"}
                 for event in reviews if "task_id" not in event["payload"]]
    return rounds, ambiguous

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
    last_reopen = next((event for event in reversed(events) if event["type"] == "drawing.reopened"
                        and drawing and event["payload"]["drawing_id"] == drawing["id"]), None)
    relevant_waivers = []
    for event in events:
        kind, payload = event["type"], event["payload"]
        if kind == "operator.override" and _scope_matches(payload["scope"], drawing, task):
            if "module" in payload["scope"]:
                evidence = (last_reopen, event) if last_reopen else (event,)
                if not drawing_checks._approved_reclaims(evidence, drawing["id"], drawing["rev"]):
                    continue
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
    document, present = ledger_close._read_p2_cached(root)
    if not present: return []
    if problems := review_debt.validate_p2(document): raise ViewInputError(problems[0]["code"], problems[0]["message"])
    return [{"id": row["id"], "artifact": row["artifact"], "waiver": row["waiver"]}
            for row in document["items"] if review_debt.waiver_active(row, now=now.isoformat())]

def _project_tier(base: Path, tier: int, verified: list[dict], events: list[dict], *, now: datetime, stage: str | None = None,
                  target_override: tuple[dict, Mapping[str, Any], str] | None = None) -> bytes | None:
    if tier == 3: return ledger_query.build_tier3(events)
    if tier == 4: return CloseDebtProjection(base).render(verified, events, now=now, stage=stage)
    drawing, registration, task_fact_drawings, valid_activations = _drawing(events)
    if target_override is not None:
        registration, contract, override_task = target_override
        drawing = {"id": registration["drawing_id"], "rev": registration["revision"]}
    else:
        contract, override_task = (_registered_contract(base, registration) if drawing else {}), None
    scopes = deferred_resume.task_scopes(verified, {event["seq"] for event in events})
    selected, states, blocks, recovered = _task_snapshot(events, drawing, scopes, task_fact_drawings, valid_activations)
    task = override_task if target_override is not None else selected
    raw_tasks = contract.get("tasks"); task_contract = next((row for row in (raw_tasks if isinstance(raw_tasks, list) else ()) if isinstance(row, Mapping) and row.get("task_id") == task), {})
    target = (drawing["id"], task) if drawing and task else None
    last_close = next((event["seq"] for event in reversed(events) if drawing
                       and event["type"] == "drawing.closed" and event["payload"]["drawing_id"] == drawing["id"]), 0)
    dispatch_stage, attempts, ended, ambiguous_dispatches = _dispatches(events, target, max(recovered.get(task, 0), last_close))
    review_rounds, ambiguous_reviews = _review_history(events, task)
    pins = ({"prd": prd} if (prd := registration.get("prd")) else {}) | (
        {"arch": arch} if (arch := contract.get("architecture", {}).get("arch")) else {})
    milestone = registration.get("milestone", contract.get("milestone"))
    failure = ended if ended and ended["outcome"] != "returned" else None
    historical_milestones = {}
    def milestone_for(pinned: dict) -> str | None:
        key = pinned["drawing_id"], pinned["revision"], pinned["drawing_hash"]
        if key not in historical_milestones:
            pinned_contract = contract if (registration.get("drawing_id"), registration.get("revision"), registration.get("drawing_hash")) == key else _registered_contract(base, pinned)
            historical_milestones[key] = pinned_contract.get("milestone")
        return historical_milestones[key]
    hints = deferred_resume.resume_hints(events, scopes, milestone_for)
    if tier == 2:
        ac_refs = frozenset((task_contract.get("traces") or {}).get("ac_refs") or ())
        special = _governance(events, now, drawing, task, pins, milestone, ac_refs, task_fact_drawings)
        special["waivers"].extend(_debt_waivers(base, now))
        special["deferred"] = hints
        if failure:
            special["last_failure"] = {key: failure[key] for key in ("dispatch_id", "outcome", "exit_code", "error_class", "blocked_code")}
        active = {key: sorted(value, key=canonical_bytes) if isinstance(value, list) else value
                  for key, value in special.items() if value}
        if ambiguity := ambiguous_dispatches + ambiguous_reviews + deferred_resume.ambiguous_lifecycle(events):
            active["ambiguous_history"] = sorted(ambiguity, key=lambda entry: entry["seq"])
        return canonical_bytes(active) if active else None

    block_codes = set(blocks.values()) | ({failure["blocked_code"]} if failure and failure["blocked_code"] else set())
    current = None if task is None else {"id": task, "state": states.get(task, "current"), "goal": task_contract.get("title"), "attempt": attempts}
    limit = agents_config.resolve(base, include_legacy=False).max_self_review_rounds
    self_review = {"limit": limit, "rounds": review_rounds if task is not None else None}
    if task is not None and ambiguous_reviews:
        self_review.update(rounds=None, ambiguous=len(ambiguous_reviews))
    projection = {"milestone": milestone, "stage": stage if stage is not None else dispatch_stage, "pins": pins,
                  "active_drawing": drawing, "current_task": current, "forbidden": sorted(set(contract.get("forbidden") or ())),
                  "blocked_codes": sorted(block_codes), "self_review": self_review}
    if hints:
        projection["deferred"] = sorted(hints, key=canonical_bytes)
    raw = canonical_bytes(projection)
    for key in ("forbidden", "goal", "deferred"):
        if len(raw) <= L1_MAX_BYTES:
            break
        if key == "goal" and isinstance(current, dict) and "goal" in current:
            current.pop("goal")
        elif isinstance(items := projection.get(key), list) and items:
            summary = ({"sha256": content_hash(items), "tasks": [f"{h['drawing_id']}/{h['task_id']}" for h in items]}
                       if key == "deferred" else {"count": len(items), "sha256": content_hash(items)})
            if len(canonical_bytes(summary)) < len(canonical_bytes(items)):
                projection[key] = summary
        raw = canonical_bytes(projection)
    return raw

def build_tier(root: str | Path, tier: int, *, now: datetime, stage: str | None = None) -> bytes | None:
    """Build canonical UTF-8 bytes (None omits L2), deriving REQ-165 hints from verified facts."""
    return FourTierRebuild(root).build(tier, now=now, stage=stage)

class FourTierRebuild:
    """Unified four-tier read-only rebuild authority (DRW-0026 ledger_view#FourTierRebuild)."""
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
    def build(self, tier: int, *, now: datetime, stage: str | None = None) -> bytes | None:
        if type(tier) is not int or tier not in TIERS:
            raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"tier must be one of {TIERS}")
        verified, events = ledger_query.load_verified_events(self.root, now=now)
        return _project_tier(self.root, tier, verified, events, now=now, stage=stage)
    def rebuild_all(self, *, now: datetime, stage: str | None = None,
                    tiers: tuple[int, ...] = TIERS) -> dict[int, bytes | None]:
        selected = tuple(tiers) if isinstance(tiers, (tuple, list)) else ()
        if not selected or any(type(t) is not int or t not in TIERS for t in selected) or len(set(selected)) != len(selected):
            raise ViewInputError("E_FIELD_OUT_OF_RANGE", f"tiers must be unique elements of {TIERS}")
        verified, events = ledger_query.load_verified_events(self.root, now=now)
        with ledger_close._p2_snapshot_scope():
            return {t: _project_tier(self.root, t, verified, events, now=now, stage=stage) for t in selected}

class CloseDebtProjection:
    """Thin tier-4 entry forwarding to ledger_close (DRW-0026 ledger_view#CloseDebtProjection)."""
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
    def render(self, verified: list[dict], events: list[dict], *, now: datetime, stage: str | None = None) -> bytes:
        return ledger_close.CloseDebtLedger(self.root).build_from_events(verified, events, now=now, stage=stage)
    def build(self, *, now: datetime, stage: str | None = None) -> bytes:
        return build_tier(self.root, 4, now=now, stage=stage)  # type: ignore[return-value]
