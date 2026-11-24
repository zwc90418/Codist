"""把 DRW-0024 的指定任务置为 current_task（task.activated）。用法：py .../activate_task.py T03"""

import pathlib
import sys
from datetime import datetime, timedelta, timezone

from codist.ledger_store import Ledger

ROOT = pathlib.Path(".")
ACTOR = {"role": "supervisor", "id": "codist.supervisor"}
DRAWING, REV = "DRW-0024", 1
TASK = sys.argv[1]

ledger = Ledger(ROOT)
events = ledger.verified_events()
target = f"{DRAWING}/{TASK}"
for event in events:
    if (event.get("type") == "task.activated"
            and (event.get("object") or {}).get("id") == target):
        print("already activated", event.get("seq"))
        raise SystemExit(0)
base = events[-1]["at"] if events else datetime.now(timezone.utc).isoformat()
if isinstance(base, str):
    stamp = datetime.fromisoformat(base.replace("Z", "+00:00")) + timedelta(seconds=1)
else:
    stamp = datetime.now(timezone.utc)
event = ledger.append(
    "task.activated",
    ACTOR,
    {"kind": "task", "id": target, "rev": REV},
    {"task_id": TASK, "drawing_id": DRAWING},
    at=stamp.isoformat(timespec="seconds"),
)
print("task.activated", target, "seq", event.get("seq"))
