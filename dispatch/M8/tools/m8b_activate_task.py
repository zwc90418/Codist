"""派工前置：把 DRW-0024/T01 置为 current_task（task.activated）。"""

import pathlib
from datetime import datetime, timedelta, timezone

from codist.ledger_store import Ledger

ROOT = pathlib.Path(".")
ACTOR = {"role": "supervisor", "id": "codist.supervisor"}
DRAWING, REV, TASK = "DRW-0024", 1, "T01"

ledger = Ledger(ROOT)
events = ledger.verified_events()
exists = any(
    event.get("type") == "task.activated"
    and (event.get("payload") or {}).get("task_id") == TASK
    and (event.get("object") or {}).get("rev") == REV
    for event in events
)
if exists:
    print("already activated")
else:
    now = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0)
    event = ledger.append(
        "task.activated", ACTOR, {"kind": "task", "id": f"{DRAWING}/{TASK}", "rev": REV},
        {"task_id": TASK, "drawing_id": DRAWING, "reason": "督导派工 T01（code_bundle 唯一受审对象清单）"},
        at=now.isoformat(),
    )
    print("activated seq", event["seq"])
