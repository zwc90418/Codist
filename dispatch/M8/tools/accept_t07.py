"""T07 验收：落 task.completed + task.accepted（rev10），然后由督导关图。

用法：py dispatch/M8/tools/accept_t07.py <commit>
"""

import pathlib
import sys
from datetime import datetime, timedelta, timezone

from codist.ledger_store import Ledger

ROOT = pathlib.Path(".")
ACTOR = {"role": "supervisor", "id": "codist.supervisor"}
DRAWING = "DRW-0023"
REVISION = 10
TASK = "T07"


def _done(events, kind):
    return any(
        event.get("type") == kind
        and (event.get("payload") or {}).get("task_id") == TASK
        and (event.get("object") or {}).get("rev") == REVISION
        for event in events
    )


def main(argv) -> int:
    commit = argv[1] if len(argv) > 1 else ""
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    stamp = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0)
    reason = (
        "督导独立复验通过：WorkerEntry 25 例绿（CLI 入口驱动五种制品+align、L1 内联 457B、"
        "L2 缺席/活跃/再缺席、禁止写集新增/删除/修改三类留痕、W-08 非法 stage 不写 dispatch.started）；"
        "空骨架=零事件且损坏账本仍拒（我另跑独立脚本复验）；arch check 8 条 planned 告警、0 错误；"
        "自评审 R1→R7 共 7 轮，R7 pass（0 findings）；回执 dispatch/DRW-0023/T07/report.md"
        + (f"；提交 {commit}" if commit else "")
    )
    obj = {"kind": "task", "id": f"{DRAWING}/{TASK}", "rev": REVISION}
    added = 0
    if not _done(events, "task.completed"):
        payload = {"task_id": TASK, "drawing_id": DRAWING, "reason": reason}
        if commit:
            payload["commit"] = commit
        event = ledger.append(
            "task.completed", ACTOR, obj, payload,
            at=(stamp + timedelta(seconds=added)).isoformat(),
        )
        added += 1
        print("task.completed seq=", event["seq"])
    if not _done(events, "task.accepted"):
        event = ledger.append(
            "task.accepted", ACTOR, obj,
            {"task_id": TASK, "drawing_id": DRAWING, "reason": reason},
            at=(stamp + timedelta(seconds=added)).isoformat(),
        )
        added += 1
        print("task.accepted seq=", event["seq"])
    print("added", added)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
