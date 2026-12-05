"""T02 验收事件（督导代落）：task.completed + task.accepted。

用法：py -X utf8 dispatch/DRW-0049/accept-t02.py --review-id <id> [--write]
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
CAP = "operator@2026-11-30:m10a-unattended#DRW-0049-rev10"
DRAWING = "DRW-0049"
TASK = "T02"

COMPLETED = (
    "T02 完成（6 轮）：交付 arch.line_limit 配置面（agents_config 放行 arch 段、arch check 打印生效值并在坏配置时启动拒并给 fix）、"
    "唯一生效行限入口 ratchet_inputs.effective_line_limit（只认已注册锚、无锚按空集、核验四份 sha）、"
    "追加等值门（payload.limit == 生效行限，落盘前拒）、无锚时增长基线按空集。"
    "督导实测十组 156 例 OK；arch check findings=[]；ledger verify --full 0"
)

ACCEPTED = (
    "T02 验收：三轮独立评审逐条关闭（c6、c7、追加门口径、无锚豁免、占位门不改写结论）。"
    "第三轮复审判 accepted：生产侧无过度收紧（rev22 400 行可注册、超限后无锚阻断、授权后首锚可注册），"
    "四个旧用例均为「换数据来源、证明同一件事」，无弱化断言。"
    "披露：为落地新规则重写了四个旧用例（rev10 授权），移除的是「无锚凭工作副本产生审批警告」这一已被 c7 取代的旧预期；"
    "未收口跨段借用、11 条历史事件缺 limit 回落、用额记拆分债三项仍留收口面"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--review-id", required=True)
    parser.add_argument("--revision", type=int, default=10)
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
        print(json.dumps(event, ensure_ascii=False, indent=2)[:300])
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
