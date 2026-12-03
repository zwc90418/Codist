"""重新激活 DRW-0056 rev2 的 T02（顺序：先 drawing.activated 再 task.activated）。"""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, "F:/codist/src")

from codist import clock, supervisor_authority as sa
from codist.ledger_store import Ledger

ROOT = Path("F:/codist")
TZ = timezone(timedelta(hours=8))
at = (datetime.now(TZ) - timedelta(seconds=30)).replace(microsecond=0).isoformat()
ledger = Ledger(ROOT)
actor = {"id": "codist.supervisor", "role": "supervisor"}
with ledger.locked():
    ledger.append("drawing.activated", actor, {"kind": "drawing", "id": "DRW-0056"},
                  {"drawing": {"id": "DRW-0056", "rev": 2}}, at=at, locked=True)
    ledger.append("task.activated", actor, {"kind": "task", "id": "DRW-0056/T02", "rev": 2},
                  {"drawing_id": "DRW-0056", "task_id": "T02",
                   "capability_ref": "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev2",
                   "reason": "rev2 重新激活 T02（补 drawing.activated 先于 task.activated 的顺序）"},
                  at=at, locked=True)
print("appended at", at)
ev = ledger.verified_events()
vis = sa._ordered_events(ev, now=clock.utc_now())
snap = sa._derive_snapshot(vis, ledger_segment="current", drawing_id="DRW-0056", task_id=None)
print("snapshot", snap)
