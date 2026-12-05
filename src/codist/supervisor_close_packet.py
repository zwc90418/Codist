"""Build close advice from the verified tick snapshot, with no I/O or execution."""

from __future__ import annotations

import re

from . import next_model, ownership, supervisor_loop, supervisor_queue

INVALID = "E_SUPERVISOR_WAKE_INVALID"


def _invalid(detail):
    return supervisor_loop.SupervisorLoopError(INVALID, "/run/inbox", detail)


def build(events, at, *, facts=None, pin=None, decision=None):
    if not events or type(events[-1].get("seq")) is not int:
        raise _invalid("close requires a verified ledger head")
    snapshot = supervisor_queue.drawing_facts(events)
    milestone = decision.milestone if decision is not None else (facts or {}).get("milestone")
    if not isinstance(milestone, str) or not re.fullmatch(r"M[0-9]+[A-Z]?", milestone):
        raise _invalid("close requires a verified milestone target")
    if any(event["type"] == "milestone.closed" and event["payload"]["milestone_id"] == milestone
           for event in events):
        raise _invalid(f"{milestone} is already closed")

    if decision is not None:
        if (decision.action != "close" or snapshot.active is not None or not snapshot.closed
                or not any(event["type"] == "milestones.confirmed" for event in events)):
            raise _invalid("queue did not verify a close target")
        target = {"kind": "milestone", "id": milestone}
        argv = ["{python}", "-m", "codist.closure", "confirm", "--milestone", milestone]
        reason = "milestone.closed is absent; run the synchronous closure check first"
        gaps = [{"kind": "event", "object": milestone, "reason": reason}]
        check = ["{python}", "-m", "codist.closure", "check", "--milestone", milestone]
    else:
        drawing = facts.get("drawing")
        if (next_model.select_stage(facts) != "close" or not isinstance(drawing, dict)
                or pin is None or snapshot.active != pin or pin.drawing_id in snapshot.closed
                or (drawing.get("id"), drawing.get("revision"), drawing.get("hash"), drawing.get("milestone"))
                != (pin.drawing_id, pin.revision, pin.drawing_hash, milestone)):
            raise _invalid("close requires the verified active drawing and revision")
        target = {"kind": "drawing", "id": pin.drawing_id, "revision": pin.revision}
        argv = ["{python}", "-m", "codist.drawing", "close", f"drawings/{pin.drawing_id}.md",
                "--reason", "{close_reason}", "--capability-ref", "{capability_ref}"]
        reason = "drawing.closed is absent"
        gaps = next_model.missing_artifacts(facts) + [
            {"kind": "event", "object": pin.drawing_id, "reason": reason},
            {"kind": "operator_input", "object": pin.drawing_id, "reason": "supply the close reason and capability reference"},
        ]
        if (task := ownership._closing_task(drawing)) and f"{pin.drawing_id}/{task}" not in facts.get("accepted_tasks", ()):
            gaps.append({"kind": "event", "object": f"{pin.drawing_id}/{task}", "reason": "closing task lacks task.accepted"})
        check = None

    return {
        "schema": "codist/supervisor-wake@1", "stage": "close", "trigger": "stage=close",
        "reason": reason, "at": at.isoformat(),
        "milestone": milestone, "target": target, "actions": ["close"], "argv": argv,
        "precheck_argv": check, "gaps": gaps, "evidence": ["ledger/"], "head_seq": events[-1]["seq"],
    }
