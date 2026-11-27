"""List open drawings with per-task state and remaining counts."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from codist import plan_model  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402
from codist.supervisor_queue import drawing_facts  # noqa: E402

fence = chr(96) * 3
events = Ledger(".").verified_events()
facts = drawing_facts(events)
print("active:", facts.active)
print("open:", [(p.drawing_id, p.revision) for p in facts.open_drawings])
print("closed:", sorted(facts.closed))
total_remaining = 0
for pin in facts.open_drawings:
    text = Path(f"drawings/{pin.drawing_id}.md").read_text(encoding="utf-8")
    block = json.loads(re.search(fence + r"codist-drawing\n(.*?)\n" + fence, text, re.S).group(1))
    rows = []
    for task in block["tasks"]:
        state = plan_model.task_state(events, pin.drawing_id, task["task_id"])
        rows.append((task["task_id"], task.get("kind"), state))
    left = [r for r in rows if r[2] not in ("accepted", "completed", "skipped")]
    total_remaining += len(left)
    print(f"{pin.drawing_id} rev{pin.revision} milestone={block.get('milestone')} "
          f"tasks={len(rows)} remaining={len(left)}")
    for task_id, kind, state in rows:
        print(f"   {task_id} {kind:10s} {state}")
print("REMAINING_TASKS_OPEN_DRAWINGS", total_remaining)
plan = json.loads(Path("docs/plan.milestones.json").read_text(encoding="utf-8"))
m9 = [req for req, ms in plan["requirement_milestone"].items() if ms == "M9"]
print("M9 reqs:", len(m9), sorted(m9))
