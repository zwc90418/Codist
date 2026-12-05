"""Print the supervisor's view of facts/stage/route after a ledger change (read-only)."""
import json
import sys

sys.path.insert(0, "F:/codist/src")
from codist import next_model, next_route, plan_model, supervisor_queue  # noqa: E402

ROOT = "F:/codist"
facts = next_route.collect_facts(ROOT)
stage = next_model.select_stage(facts)
print("stage", stage, "milestone", facts.get("milestone"), "milestone_closed", facts.get("milestone_closed"))
drawing = facts.get("drawing") or {}
print("drawing", drawing.get("id"), "rev", drawing.get("revision"), "drift", facts.get("drawing_drift"))
cur = facts.get("current_task") or {}
print("current_task", cur.get("task_id"), cur.get("kind"))
print("task_states", facts.get("task_states"))
pending = next_model._pending_task(facts)
print("pending_task", pending.get("task_id") if pending else None)
route = next_model.route_fields("dispatch", facts) if stage == "dispatch" else {}
print("route target", route.get("target"))
for tid in ("T01", "T02", "T03", "T04"):
    print(" state", tid, plan_model.task_state(facts.get("_events") or [], "DRW-0032", tid) if facts.get("_events") else "")
