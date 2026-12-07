"""One-time DRW-0065 rev1/T01 repair bootstrap.

Run this file without arguments from the project checkout.  It never starts a
supervisor and it has no generic drawing/task/round/build command line surface.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from codist import arch_impact, clock, drawing_registry, ledger_store, supervisor_adhoc, supervisor_queue, supervisor_reconcile
from codist.canonical import canonical_bytes
from codist.ledger_core import DRAWING_ACTIVATED, ZERO_HASH
from codist.supervisor_lease import LeaseError, LeaseStore, caller_from_env, record_capability_denied

DRAWING_ID = "DRW-0065"
REVISION = 1
TASK_ID = "T01"
REPAIR_ROUND = 1
PURPOSE = "one-time-repair-bootstrap"
CAPABILITY_REF = "operator@2026-12-06T06:30-05:00:m10-remediation-v3-f02-f04#DRW-0065-bootstrap"
SCOPE = {
    "drawing_id": DRAWING_ID,
    "revision": REVISION,
    "task_id": TASK_ID,
    "repair_round": REPAIR_ROUND,
    "purpose": PURPOSE,
}
OVERRIDE_REASON = "One-time operator-authorized repair bootstrap for DRW-0065 rev1/T01 round 1."


class BootstrapError(RuntimeError):
    def __init__(self, code: str, path: str, detail: str) -> None:
        self.code = code
        self.path = path
        self.detail = detail
        super().__init__(f"{code}: {path}: {detail}")


def _reject(code: str, path: str, detail: str) -> None:
    raise BootstrapError(code, path, detail)


def _head_hash(history: list[dict[str, Any]]) -> str:
    return history[-1]["hash"] if history else ZERO_HASH


def _validate_lease(lease_store: LeaseStore, caller: Any, ledger: ledger_store.Ledger | None = None) -> dict[str, str]:
    try:
        lease = lease_store.verify(caller, command="queue.add")
    except LeaseError as exc:
        if exc.denial is not None:
            record_capability_denied(
                lease_store.root,
                exc.denial,
                now=clock.utc_now,
                obj={"kind": "system", "id": "supervisor"},
                ledger=ledger,
            )
        raise
    actor_id = caller.actor_id.strip() if isinstance(caller.actor_id, str) and caller.actor_id.strip() else lease.session_id
    return {"role": "supervisor", "id": actor_id[:128]}


def _scope_exact(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    try:
        return canonical_bytes(value) == canonical_bytes(SCOPE)
    except (TypeError, ValueError, UnicodeError):
        return False


def _select_override(events: list[dict[str, Any]]) -> dict[str, Any] | None:
    same_capability = [
        event for event in events
        if event.get("type") == "operator.override"
        and isinstance(event.get("payload"), dict)
        and event["payload"].get("capability_ref") == CAPABILITY_REF
    ]
    if not same_capability:
        return None
    for event in same_capability:
        actor = event.get("actor") or {}
        if not isinstance(actor, dict) or actor.get("role") != "supervisor" or not _scope_exact(event["payload"].get("scope")):
            _reject("E_BOOTSTRAP_SCOPE_MISMATCH", "/operator.override", "existing override actor or scope is not exact")
    return min(same_capability, key=lambda event: event["seq"])


def _assert_not_consumed(history: list[dict[str, Any]], override_seq: int | None) -> None:
    for event in history:
        if event.get("type") != DRAWING_ACTIVATED or not isinstance(event.get("payload"), dict):
            continue
        drawing = event["payload"].get("drawing")
        if drawing == {"id": DRAWING_ID, "rev": REVISION}:
            _reject("E_BOOTSTRAP_ALREADY_ACTIVE", "/drawing.activated", "DRW-0065 rev1 is already activated")
        if override_seq is not None and event.get("cause_seq") == override_seq:
            _reject("E_BOOTSTRAP_ALREADY_CONSUMED", "/drawing.activated", "override seq is already consumed")


def _verify_pin(
    root: Path,
    events: list[dict[str, Any]],
    facts: supervisor_queue.DrawingFacts,
    pin: supervisor_queue.DrawingPin,
    label: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    if facts.registered.get((pin.drawing_id, pin.revision)) != pin:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", f"/{label}", "pin is not the registered ledger pin")
    registration = next(
        (
            event for event in reversed(events)
            if event.get("type") == "drawing.validated"
            and isinstance(event.get("payload"), dict)
            and event["payload"].get("drawing_id") == pin.drawing_id
            and event["payload"].get("revision") == pin.revision
            and event["payload"].get("drawing_hash") == pin.drawing_hash
        ),
        None,
    )
    if registration is None:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", f"/{label}", "drawing.validated event is missing")
    entry = drawing_registry.find_entry(drawing_registry.load_registry(root), pin.drawing_id, pin.revision)
    if entry is None or entry.get("drawing_hash") != pin.drawing_hash:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", f"/{label}", "registry hash does not match the ledger pin")
    payload = registration["payload"]
    if entry.get("prd_hash") != payload["prd"]["hash"]:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", f"/{label}", "registry PRD hash does not match the ledger")
    _, problem = drawing_registry._artifact_matches(root, payload)
    if problem is not None:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", f"/{label}", problem)
    block = drawing_registry._registered_text_block(root, pin.drawing_id, pin.revision, pin.drawing_hash)
    if block is None:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", f"/{label}", "registered drawing source is unavailable")
    return block, registration


def _verify_registered_pair(root: Path, events: list[dict[str, Any]], block: dict[str, Any], registration: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    prd = block.get("prd")
    arch = (block.get("architecture") or {}).get("arch") if isinstance(block.get("architecture"), dict) else None
    if not isinstance(prd, dict) or set(prd) != {"id", "rev", "hash"}:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", "/prd", "drawing PRD pin is missing or malformed")
    if not isinstance(arch, dict) or set(arch) != {"arch_id", "revision", "hash"}:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", "/arch", "drawing ARCH pin is missing or malformed")
    if type(prd["rev"]) is not int or type(arch["revision"]) is not int:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", "/pair", "PRD and ARCH revisions must be integers")
    if registration["payload"].get("prd") != prd:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", "/prd", "drawing registration and source PRD pins differ")
    prd_events = [
        event for event in events
        if event.get("type") == "prd.registered"
        and event.get("payload", {}).get("prd_id") == prd["id"]
        and event.get("payload", {}).get("revision") == prd["rev"]
        and event.get("payload", {}).get("prd_hash") == prd["hash"]
    ]
    arch_events = [
        event for event in events
        if event.get("type") == "arch.registered"
        and event.get("payload", {}).get("arch_id") == arch["arch_id"]
        and event.get("payload", {}).get("revision") == arch["revision"]
        and event.get("payload", {}).get("arch_hash") == arch["hash"]
    ]
    if not prd_events or not arch_events:
        _reject("E_BOOTSTRAP_PIN_MISMATCH", "/pair", "drawing PRD/ARCH pair is not registered with the same hashes")
    return prd, arch


def _check_dependencies(
    root: Path,
    events: list[dict[str, Any]],
    facts: supervisor_queue.DrawingFacts,
    repair_pin: supervisor_queue.DrawingPin,
    repair_block: dict[str, Any],
    gate_at: Any,
) -> None:
    queue = supervisor_queue.SupervisorQueue(root, now_fn=lambda: gate_at).read()
    if any(item.drawing_id == DRAWING_ID for item in queue.pending):
        _reject("E_BOOTSTRAP_ALREADY_PENDING", "/queue", "DRW-0065 is already pending")
    cache: dict[supervisor_queue.DrawingPin, dict[str, Any]] = {repair_pin: repair_block}

    def block_for(pin: supervisor_queue.DrawingPin) -> dict[str, Any]:
        if pin not in cache:
            cache[pin] = _verify_pin(root, events, facts, pin, f"/dependencies/{pin.drawing_id}")[0]
        return cache[pin]

    def dependencies_for(pin: supervisor_queue.DrawingPin) -> frozenset[str]:
        return supervisor_queue.dependencies(block_for(pin), pin.drawing_id)

    supervisor_queue.check_order(
        (repair_pin, *facts.open_drawings, *queue.pending),
        facts.closed,
        dependencies_for,
    )


def _assert_dispatch_ready(
    project_root: Path,
    lease_store: LeaseStore,
    budget_client: tuple[Any, Any] | None,
) -> None:
    adhoc_state = supervisor_adhoc._read_state(project_root, lease_store)
    if adhoc_state.status != "idle" or adhoc_state.resume_pending:
        _reject(
            "E_BOOTSTRAP_ADHOC_NOT_IDLE",
            "/adhoc",
            "repair bootstrap requires adhoc status=idle and resume_pending=false",
        )
    if budget_client is not None and budget_client[0].read().duty.status != "running":
        _reject(
            "E_BOOTSTRAP_BUDGET_NOT_RUNNING",
            "/budget/duty",
            "repair bootstrap requires configured supervisor budget duty status=running",
        )


def _bootstrap(root: str | Path) -> dict[str, Any]:
    project_root = Path(root).resolve()
    caller = caller_from_env()
    lease_store = LeaseStore(project_root)
    actor = _validate_lease(lease_store, caller)
    store = ledger_store.Ledger(project_root)

    with supervisor_adhoc._state_locked(project_root, retries=20):
        with store.locked():
            gate_at, visible, physical = store.gate_view()
            actor = _validate_lease(lease_store, caller, store)
            if os.path.lexists(project_root / supervisor_queue.WAKE_PATH):
                _reject("E_BOOTSTRAP_WAKE_PENDING", "/wake_packet", "supervisor wake packet already exists")
            override = _select_override(visible)
            override_seq = override["seq"] if override is not None else None
            _assert_not_consumed(physical, override_seq)

            if supervisor_reconcile.fold_dispatch_states(visible).in_flight:
                _reject("E_BOOTSTRAP_INFLIGHT", "/dispatch", "main or adhoc dispatch is still in flight")
            budget_client = supervisor_adhoc._budget_client(project_root, lambda: gate_at)
            if budget_client is not None and budget_client[1] is not None and budget_client[1].is_active:
                _reject("E_BOOTSTRAP_INFLIGHT", "/budget", "budget still tracks an active run")
            _assert_dispatch_ready(project_root, lease_store, budget_client)

            facts = supervisor_queue.drawing_facts(visible)
            if DRAWING_ID in facts.closed:
                _reject("E_BOOTSTRAP_ALREADY_CLOSED", "/drawing.closed", "DRW-0065 is already closed")
            if any(drawing_id == DRAWING_ID and revision > REVISION for drawing_id, revision in facts.registered):
                _reject("E_BOOTSTRAP_REVISION_SUPERSEDED", "/drawing.validated", "DRW-0065 has a higher registered revision")
            if facts.active is None:
                _reject("E_BOOTSTRAP_ACTIVE_MISSING", "/drawing", "no active drawing exists")
            if facts.active.drawing_id == DRAWING_ID:
                _reject("E_BOOTSTRAP_ALREADY_ACTIVE", "/drawing.activated", "DRW-0065 is already active")
            _verify_pin(project_root, visible, facts, facts.active, "/active")
            repair_pin = facts.registered.get((DRAWING_ID, REVISION))
            if repair_pin is None:
                _reject("E_BOOTSTRAP_NOT_REGISTERED", "/drawing", "DRW-0065 rev1 is not registered")
            repair_block, repair_registration = _verify_pin(
                project_root, visible, facts, repair_pin, "/repair"
            )
            tasks = repair_block.get("tasks")
            task = next((item for item in tasks if isinstance(item, dict) and item.get("task_id") == TASK_ID), None) if isinstance(tasks, list) else None
            if task is None or task.get("kind") != "fix-only":
                _reject("E_BOOTSTRAP_TASK_MISMATCH", "/task", "DRW-0065 rev1/T01 must be a fix-only task")
            if repair_registration["payload"].get("task_ids") != [TASK_ID]:
                _reject("E_BOOTSTRAP_TASK_MISMATCH", "/task", "DRW-0065 rev1 must contain only T01")
            prd, arch = _verify_registered_pair(project_root, visible, repair_block, repair_registration)
            hold = arch_impact.check_hold(
                project_root,
                "dispatch_request",
                events=visible,
                prd_id=prd["id"],
                prd_rev=prd["rev"],
                arch_id=arch["arch_id"],
                arch_rev=arch["revision"],
                drawing_id=DRAWING_ID,
                milestone=repair_block.get("milestone"),
                task=f"{DRAWING_ID}/{TASK_ID}",
                task_kind=task["kind"],
                now=gate_at.isoformat(),
            )
            if hold:
                _reject("E_IMPACT_HOLD", "/dispatch_request", "unresolved impact hold")
            _check_dependencies(project_root, visible, facts, repair_pin, repair_block, gate_at)

            if override is None:
                override = store.append(
                    "operator.override",
                    actor,
                    {"kind": "drawing", "id": DRAWING_ID},
                    {
                        "capability_ref": CAPABILITY_REF,
                        "reason": OVERRIDE_REASON,
                        "scope": dict(SCOPE),
                    },
                    locked=True,
                    expected_head=_head_hash(physical),
                )
                override_seq = override["seq"]

            actor = _validate_lease(lease_store, caller, store)
            physical = store._write_history()
            _assert_not_consumed(physical, override_seq)
            activation = store.append(
                DRAWING_ACTIVATED,
                actor,
                {"kind": "drawing", "id": DRAWING_ID},
                {"drawing": {"id": DRAWING_ID, "rev": REVISION}},
                locked=True,
                cause_seq=override_seq,
                expected_head=_head_hash(physical),
            )
            return {
                "override_seq": override_seq,
                "activation_seq": activation["seq"],
                "head": activation["hash"],
            }


def main() -> int:
    if len(sys.argv) != 1:
        print(json.dumps({"ok": False, "code": "E_FIELD_OUT_OF_RANGE", "path": "/args"}, sort_keys=True))
        return 2
    try:
        result = _bootstrap(PROJECT_ROOT)
    except BootstrapError as exc:
        print(json.dumps({"ok": False, "code": exc.code, "path": exc.path}, sort_keys=True))
        return 2
    except Exception as exc:
        code = getattr(exc, "code", "E_INTERNAL")
        print(json.dumps({"ok": False, "code": code if isinstance(code, str) else "E_INTERNAL"}, sort_keys=True))
        return 3 if code == "E_INTERNAL" else 2
    print(json.dumps({"ok": True, **result}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
