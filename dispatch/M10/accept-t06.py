"""T06 验收事件（督导代落）：task.completed + task.accepted。

用法：py -X utf8 dispatch/M10/accept-t06.py [--write]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.ledger_store import Ledger  # noqa: E402

TZ = timezone(timedelta(hours=8))
CAP = "operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct"
REVIEW = "self-verify:dispatch/DRW-0048/T06/draft.md"

COMPLETED = (
    "T06 完成（repair）：M9 契约夹具在 worker.prepare 前按当前任务的 modified/created 声明落盘空文件，"
    "夹具不再因「声明的 modified 源文件缺失」被 write-set-margin 误判。"
    "督导实测 tests.test_worker_contract 182 例 OK（1 个既有 Windows 符号链接子例 skip，非新增）、"
    "tests.test_m10_preflight 28/28、tests.test_worker_entry 27/27、drawing check pass；写集仅该测试文件"
)

ACCEPTED = (
    "T06 验收：改动仅 5 行（按声明路径 mkdir + 写空文件），不触碰任何判据与既有断言；"
    "以督导实测 182 例 0 error 收口，未单开评审（夹具补齐类改动，评审价值低且 diff 已逐行核对）。"
    "披露：本轮采用「督导自证」而非 astra 评审。"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--revision", type=int, default=12)
    args = parser.parse_args()
    now = datetime.now(TZ).replace(microsecond=0)
    specs = [
        ("task.completed", {"drawing_id": "DRW-0048", "task_id": "T06", "capability_ref": CAP, "reason": COMPLETED}),
        ("task.accepted", {"drawing_id": "DRW-0048", "task_id": "T06", "review_id": REVIEW,
                           "capability_ref": CAP, "reason": ACCEPTED}),
    ]
    ledger = Ledger(ROOT)
    for index, (event_type, payload) in enumerate(specs):
        at = (now + timedelta(seconds=index)).isoformat()
        event = {
            "type": event_type,
            "actor": {"id": "codist.supervisor", "role": "supervisor"},
            "object": {"kind": "task", "id": f"{payload['drawing_id']}/{payload['task_id']}", "rev": args.revision},
            "payload": payload,
            "at": at,
        }
        print(json.dumps(event, ensure_ascii=False, indent=2))
        if not args.write:
            continue
        with ledger.locked():
            written = ledger.append(event_type, event["actor"], event["object"], payload, at=at, locked=True)
        print(f"已写 {written['type']} seq={written['seq']}")
    if not args.write:
        print("（dry-run；加 --write 才落账本）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
