"""M8a 记账：为 T01–T06 落 ``task.accepted``（督导验收事实）。

幂等：同一 ``task_id`` 已有 ``task.accepted`` 就跳过，不重复追加。
事实来源：``dispatch/DRW-0023/T0N/report.md`` + 自评审 ``review-rN.json``（pass）+ 提交。
"""

import json
import pathlib
import sys
from datetime import datetime, timedelta, timezone

from codist.ledger_store import Ledger

ROOT = pathlib.Path(".")
ACTOR = {"role": "supervisor", "id": "codist.supervisor"}

# (task_id, commit, 通过的轮次, 证据)
TASKS = [
    ("T01", "75a4986", 5, "tests.test_agents_config 6 例绿（agents_config/config/review 轮次裁决）"),
    ("T02", "d15dc47", 5, "tests.test_channel_adapter 3 例绿（两方法协议/串行探针/15m-1h-3h/三通道离线回放）"),
    ("T03", "8755e71", 3, "tests.test_worker_status 2 例绿（逐块落盘/11 字段原子 status/watch 增量读尾）"),
    ("T04", "eee6710", 3, "tests.test_worker_notifier 7 例绿（七种终态信封/回调一次与零次）"),
    ("T05", "91608ae", 9, "tests.test_ledger_view 26 例绿（L1=575B/空 L2=0B/CLI 退出码）"),
    ("T06", "750f580", 10, "tests.test_deferred_resume 12 例绿（resume_after/L2 派生/ambiguous_history）"),
]


def main() -> int:
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    accepted = {
        e["payload"]["task_id"]
        for e in events
        if e.get("type") == "task.accepted" and isinstance(e.get("payload"), dict)
    }
    stamp = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0)
    added = 0
    for index, (task, commit, round_no, evidence) in enumerate(TASKS):
        # 账本口径：task_id 是图纸内的短号（"T01"），归属靠 payload.drawing_id；
        # 带 "DRW-0023/" 前缀的写法只有 plan/next 不认（2026-11-23 19:30 已踩过一次）。
        task_id = task
        if task_id in accepted:
            print(f"skip {task_id}: already accepted")
            continue
        at = (stamp + timedelta(seconds=index)).isoformat()
        payload = {
            "task_id": task_id,
            "drawing_id": "DRW-0023",
            "reason": (
                f"督导验收回填：{evidence}；自评审第 {round_no} 轮 pass"
                f"（dispatch/DRW-0023/{task}/review-r{round_no}.json）；"
                f"回执 dispatch/DRW-0023/{task}/report.md；提交 {commit}"
            ),
        }
        event = ledger.append(
            "task.accepted", ACTOR, {"kind": "task", "id": task_id}, payload, at=at,
        )
        added += 1
        print(f"accepted {task_id} seq={event['seq']} at={at}")
    print(f"added={added}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
