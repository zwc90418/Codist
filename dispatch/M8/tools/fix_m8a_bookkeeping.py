"""M8a 记账修正：补齐 T01–T06 的正确对象归属，并激活 T07。

背景（已写进 OPS-LOG §14）：19:30 的两批事件各自只对了一半——
- 第一批 ``payload.task_id = "DRW-0023/T01"``（plan/next 只认图纸内短号 ``T01``）；
- 第二批 ``object.id = "T01"``（ledger_view 要求任务对象写全 ``DRW-0023/T01`` + ``rev``）。
两批都能通过校验器，但 ``ledger_view`` 的状态机只认第二条件，``plan`` 只认第一条件。

本脚本只做“正向补齐”，不删不改既有事件（账本追加式）：
- T01–T06：``task.completed``（带 commit）+ ``task.accepted``，对象为
  ``{"kind":"task","id":"DRW-0023/T0N","rev":9}``，payload 为 ``task_id="T0N"`` + ``drawing_id``；
- T07：``task.activated``（对象同上，payload ``task_id="T07"``），使 L1 的
  ``current_task`` 变成 ``T07``。

幂等：按（对象 id, payload.task_id）判定是否已经补过。
"""

import json
import pathlib
import sys
from datetime import datetime, timedelta, timezone

from codist.ledger_store import Ledger

ROOT = pathlib.Path(".")
ACTOR = {"role": "supervisor", "id": "codist.supervisor"}
DRAWING = "DRW-0023"
REVISION = 9

# (短号, 提交, 自评审通过轮次, 证据)
TASKS = [
    ("T01", "75a4986", 5, "tests.test_agents_config 6 例绿（agents_config/config/review 轮次裁决）"),
    ("T02", "d15dc47", 5, "tests.test_channel_adapter 3 例绿（两方法协议/串行探针/15m-1h-3h/三通道离线回放）"),
    ("T03", "8755e71", 3, "tests.test_worker_status 2 例绿（逐块落盘/11 字段原子 status/watch 增量读尾）"),
    ("T04", "eee6710", 3, "tests.test_worker_notifier 7 例绿（七种终态信封/回调一次与零次）"),
    ("T05", "91608ae", 9, "tests.test_ledger_view 26 例绿（L1=575B/空 L2=0B/CLI 退出码）"),
    ("T06", "750f580", 10, "tests.test_deferred_resume 12 例绿（resume_after/L2 派生/ambiguous_history）"),
]


def _already(events, kind, task, *, proper=True):
    for event in events:
        if event.get("type") != kind:
            continue
        payload = event.get("payload")
        if not isinstance(payload, dict) or payload.get("task_id") != task:
            continue
        obj = event.get("object") or {}
        if proper and obj.get("id") != f"{DRAWING}/{task}":
            continue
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
            f"督导验收回填：{evidence}；自评审第 {round_no} 轮 pass"
            f"（dispatch/DRW-0023/{task}/review-r{round_no}.json）；"
            f"回执 dispatch/DRW-0023/{task}/report.md；提交 {commit}"
        )
        obj = {"kind": "task", "id": f"{DRAWING}/{task}", "rev": REVISION}
        if not _already(events, "task.completed", task):
            at = (stamp + timedelta(seconds=index)).isoformat()
            index += 1
            event = ledger.append(
                "task.completed", ACTOR, obj,
                {"task_id": task, "drawing_id": DRAWING, "commit": commit, "reason": reason},
                at=at,
            )
            added += 1
            print(f"completed {DRAWING}/{task} seq={event['seq']}")
        if not _already(events, "task.accepted", task):
            at = (stamp + timedelta(seconds=index)).isoformat()
            index += 1
            event = ledger.append(
                "task.accepted", ACTOR, obj,
                {"task_id": task, "drawing_id": DRAWING, "reason": reason},
                at=at,
            )
            added += 1
            print(f"accepted  {DRAWING}/{task} seq={event['seq']}")
    if not _already(events, "task.activated", "T07", proper=False):
        at = (stamp + timedelta(seconds=index)).isoformat()
        event = ledger.append(
            "task.activated", ACTOR, {"kind": "task", "id": f"{DRAWING}/T07", "rev": REVISION},
            {"task_id": "T07", "drawing_id": DRAWING,
             "reason": "督导派工 T07（M8a 收口任务 worker 编排）"},
            at=at,
        )
        added += 1
        print(f"activated {DRAWING}/T07 seq={event['seq']}")
    print(f"added={added}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
