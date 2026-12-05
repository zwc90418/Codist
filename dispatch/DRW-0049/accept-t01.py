"""T01 验收事件（督导代落）：task.completed + task.accepted。

用法：py -X utf8 dispatch/DRW-0049/accept-t01.py --review-id <id> [--write]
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
CAP = "operator@2026-11-30:m10a-unattended#DRW-0049-rev4"
DRAWING = "DRW-0049"
TASK = "T01"

COMPLETED = (
    "T01 完成（8 轮）：交付 ratchet.allocated 载体（事件闭集 + 深验 + 追加期量测/身份/占用校验）"
    "与 arch_headroom 额度算术（增量口径、意图绑定、收口失效、公开判据与生产门一致）。"
    "督导实测 131 例 OK；arch check findings=[]；ledger verify --full 0；ARCH rev55 把 arch_headroom 转正并结算到实测"
)

ACCEPTED = (
    "T01 验收：八轮修复把 astra 四轮的 P0/P1 逐条关闭（写入期量测 from==实测、信封身份、"
    "只有成立的分配占特批、形状表接受 measured_from 且追加期覆盖外部自报值）。"
    "反例 B（limit==生效行限）按计划移交 T02，理由：需要 agents_config 放开 arch 段，属 T02 写集。"
    "披露：ratchet.allocated 的 from/limit 仍是写入方声明，靠 min(from,measured)/min(limit,现行行限) 夹住，"
    "未引入可信量测快照；未收口期间跨段借用、历史缺 limit 回落、用额记拆分债三项留收口面"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--review-id", required=True)
    parser.add_argument("--revision", type=int, default=4)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    now = datetime.now(TZ).replace(microsecond=0)
    specs = [
        ("task.completed", {"drawing_id": DRAWING, "task_id": TASK,
                            "capability_ref": CAP, "reason": COMPLETED}),
        ("task.accepted", {"drawing_id": DRAWING, "task_id": TASK, "review_id": args.review_id,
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
        print(json.dumps(event, ensure_ascii=False, indent=2)[:400])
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
