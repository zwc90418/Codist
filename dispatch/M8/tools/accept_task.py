"""通用验收：落 task.completed + task.accepted（参数：task_id commit）。

用法：py dispatch/M8/tools/accept_task.py T01 <commit> "<证据摘要>"
"""

import pathlib
import sys
from datetime import datetime, timedelta, timezone

from codist.ledger_store import Ledger

ROOT = pathlib.Path(".")
ACTOR = {"role": "supervisor", "id": "codist.supervisor"}
DRAWING, REV = "DRW-0024", 1

TASK = sys.argv[1]
COMMIT = sys.argv[2] if len(sys.argv) > 2 else ""
EVIDENCE = sys.argv[3] if len(sys.argv) > 3 else ""


def main() -> int:
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    stamp = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0)
    reason = f"督导独立复验通过：{EVIDENCE}" + (f"；提交 {COMMIT}" if COMMIT else "")
    obj = {"kind": "task", "id": f"{DRAWING}/{TASK}", "rev": REV}
    added = 0
    for kind in ("task.completed", "task.accepted"):
        exists = any(
            e.get("type") == kind
            and (e.get("payload") or {}).get("task_id") == TASK
            and (e.get("object") or {}).get("rev") == REV
            for e in events
        )
        if exists:
            continue
        payload = {"task_id": TASK, "drawing_id": DRAWING, "reason": reason}
        if kind == "task.completed" and COMMIT:
            payload["commit"] = COMMIT
        event = ledger.append(
            kind, ACTOR, obj, payload,
            at=(stamp + timedelta(seconds=added)).isoformat(),
        )
        added += 1
        print(kind, "seq", event["seq"])
    print("added", added)
    return 0


if __name__ == "__main__":
    sys.exit(main())
