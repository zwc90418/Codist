"""DRW-0058/T03 验收事件（督导代落）：task.completed + task.accepted。

用法（默认只打印，`--write` 才落账本）：
    E:\\python\\python.exe -X utf8 dispatch/DRW-0058/T03/accept-t03.py [--write]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.ledger_store import Ledger  # noqa: E402

TZ = timezone(timedelta(hours=8))
CAP = "operator@2026-12-04T06:20-05:00:m10b-close-t03#DRW-0058-T03"
REVISION = 2

COMPLETED = (
    "T03 完成：新建 src/codist/cross_dispatch_prior.py（197 行）——按已验证 worker 派发顺序与派发内轮次选最近正式报告，"
    "绑定路径/报告与作答 SHA-256/派发 ID/轮次；显式指定更早报告以 E_FIELD_OUT_OF_RANGE 拒（消息点出工具判定值）；"
    "同派发跳轮与跨派发跳过已落盘中间轮次均以 E_REVIEW_RECORD_STALE 拒。dispatch.py 薄导出入口（791 行不变）、"
    "submit.py 接入只读连续性核验（719→720）。新增 tests/test_m10_cross_dispatch.py（159 行，25 条断言，真实临时根 + 真实账本事件）。"
)

ACCEPTED = (
    "T03 验收：独立只读评审 {review} = {verdict}；督导复跑三条判据 AC-228/c1、c2、c3 全绿；"
    "无 review*.py 改动；行数 197/791/720 均在图纸预算内；三条变异（改单字节、采信调用方路径、删连续性检查）均能变红。"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--review", required=True, help="评审结论文件，如 carbon:dispatch/DRW-0058/T03/carbon-r1.md")
    parser.add_argument("--verdict", default="pass", help="评审结论（pass / fail）")
    args = parser.parse_args()
    now = datetime.now(TZ).replace(microsecond=0)
    specs = [
        ("task.completed", {"drawing_id": "DRW-0058", "task_id": "T03", "capability_ref": CAP,
                            "reason": COMPLETED}),
        ("task.accepted", {"drawing_id": "DRW-0058", "task_id": "T03", "review_id": args.review,
                           "capability_ref": CAP,
                           "reason": ACCEPTED.format(review=args.review, verdict=args.verdict)}),
    ]
    ledger = Ledger(ROOT)
    for index, (event_type, payload) in enumerate(specs):
        at = (now + timedelta(seconds=index)).isoformat()
        identity = f"{payload['drawing_id']}/{payload['task_id']}"
        event = {
            "type": event_type,
            "actor": {"id": "codist.supervisor", "role": "supervisor"},
            "object": {"kind": "task", "id": identity, "rev": REVISION},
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
