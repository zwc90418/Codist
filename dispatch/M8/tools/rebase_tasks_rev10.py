"""图纸升 rev10 后，把 T01–T06 的受理事实与 T07 的激活重绑到 rev10。

``ledger_view._task_snapshot`` 按 ``object.rev`` 精确匹配：amending 到 rev10 后，
rev9 上落的 task 事件不再计入。这里按新 revision 重述同一批事实（不改内容，只重绑版本），
避免“改了图纸就丢进度”。
"""

import json
import pathlib
import sys
from datetime import datetime, timedelta, timezone

from codist.ledger_store import Ledger

ROOT = pathlib.Path(".")
ACTOR = {"role": "supervisor", "id": "codist.supervisor"}
DRAWING = "DRW-0023"
REVISION = 10

TASKS = [
    ("T01", "75a4986", 5, "tests.test_agents_config 6 例绿"),
    ("T02", "d15dc47", 5, "tests.test_channel_adapter 3 例绿"),
    ("T03", "8755e71", 3, "tests.test_worker_status 2 例绿"),
    ("T04", "eee6710", 3, "tests.test_worker_notifier 7 例绿"),
    ("T05", "91608ae", 9, "tests.test_ledger_view 26 例绿"),
    ("T06", "750f580", 10, "tests.test_deferred_resume 12 例绿"),
]


def _has(events, kind, task):
    for event in events:
        if event.get("type") != kind:
            continue
        payload = event.get("payload") or {}
        obj = event.get("object") or {}
        if payload.get("task_id") == task and obj.get("rev") == REVISION:
            return True
    return False


def main() -> int:
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    stamp = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0)
    index = 0
    added = 0
    for task, commit, round_no, evidence in TASKS:
        reason = (
            f"rev10 重绑（图纸 amend 后按新版本重述同一批受理事实）：{evidence}；"
            f"自评审第 {round_no} 轮 pass；回执 dispatch/DRW-0023/{task}/report.md；提交 {commit}"
        )
        obj = {"kind": "task", "id": f"{DRAWING}/{task}", "rev": REVISION}
        for kind in ("task.completed", "task.accepted"):
            if _has(events, kind, task):
                continue
            at = (stamp + timedelta(seconds=index)).isoformat()
            index += 1
            payload = {"task_id": task, "drawing_id": DRAWING, "reason": reason}
            if kind == "task.completed":
                payload["commit"] = commit
            event = ledger.append(kind, ACTOR, obj, payload, at=at)
            added += 1
            print(f"{kind:15s} {DRAWING}/{task} seq={event['seq']}")
    if not _has(events, "task.activated", "T07"):
        at = (stamp + timedelta(seconds=index)).isoformat()
        event = ledger.append(
            "task.activated", ACTOR, {"kind": "task", "id": f"{DRAWING}/T07", "rev": REVISION},
            {"task_id": "T07", "drawing_id": DRAWING,
             "reason": "rev10 重绑：T07 仍为当前任务（授权修复 build_tier 空骨架误判）"},
            at=at,
        )
        added += 1
        print(f"task.activated  {DRAWING}/T07 seq={event['seq']}")
    print(f"added={added}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
