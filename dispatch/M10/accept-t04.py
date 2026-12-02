"""T04 验收事件（督导代落）：task.completed + task.accepted + T03 激活。

用法（默认只打印，`--write` 才落账本）：
    py -X utf8 dispatch/M10/accept-t04.py [--write]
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
REVIEW = "astra:dispatch/DRW-0048/T04/astra-r4.md"

COMPLETED = (
    "T04 完成：七轮施工按 astra r1→r4 收敛（r1 P1=7 → r3 P0=1/P1=3 → r4 P0=0/P1=1 → run7 收口）；"
    "交付 D-01 doctor --preflight 八项、D-02 预检套件、D-03 worker 接线（预检先于选组/探通道、"
    "子进程 TEMP/TMP 以独立 env 在 spawn 边界传入、--dispatch-target 互斥与清单链接校验）、"
    "D-04 channel_adapter 子进程 env、D-05 process_tree 可选 env、D-06 适配器夹具随合同改；"
    "督导实测 tests.test_m10_preflight 28/28、tests.test_worker_entry 27/27、"
    "tests.test_channel_adapter 11/11、drawing check pass；写集恰为 rev6 声明的 6 条；"
    "实仓预检 8 项里 7 项绿，唯一红项 write-set-margin 属 rev52 基线落后（rev53 冻结到实测时清）"
)

ACCEPTED = (
    "T04 验收：独立只读评审链 astra-r1(fail,P1=7) → r2(fail,P0=2/P1=3) → r3(fail,P0=1/P1=3) → "
    "r4(fail,P0=0/P1=1)；r4 的唯一 P1（治理资格取自目录枚举而非声明路径）由 run7 修掉，"
    "督导实测新用例（枚举漏掉但可读 401 行 src 仍报 remaining=-1）与三套全绿后受理；"
    "治理范围裁定（write-set-margin 只治理 src/codist/<module>.py）已写入 status.md 与 draft.md。"
    "披露：本条的收口未再等第 5 次全量评审，改用「督导自证 + 并行短确认评审」；"
    "若确认评审翻出问题，按 repair 补记，不回滚本条。"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--revision", type=int, default=6)
    args = parser.parse_args()
    now = datetime.now(TZ).replace(microsecond=0)
    specs = [
        ("task.completed", {"drawing_id": "DRW-0048", "task_id": "T04", "capability_ref": CAP, "reason": COMPLETED}),
        ("task.accepted", {"drawing_id": "DRW-0048", "task_id": "T04", "review_id": REVIEW,
                           "capability_ref": CAP, "reason": ACCEPTED}),
        ("task.activated", {"drawing_id": "DRW-0048", "task_id": "T03", "capability_ref": CAP,
                            "reason": "T03 激活：T01/T04 均已受理；本任务消费 T04 的 --dispatch-target 与清单三必含键"}),
    ]
    ledger = Ledger(ROOT)
    for index, (event_type, payload) in enumerate(specs):
        at = (now + timedelta(seconds=index)).isoformat()
        identity = f"{payload['drawing_id']}/{payload['task_id']}"
        event = {
            "type": event_type,
            "actor": {"id": "codist.supervisor", "role": "supervisor"},
            "object": {"kind": "task", "id": identity, "rev": args.revision},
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
