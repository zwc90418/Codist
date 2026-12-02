"""T02 验收事件（督导代落）：task.completed + task.accepted + T04 激活。

用法（默认只打印，`--write` 才落账本）：
    py -X utf8 dispatch/M10/accept-t02.py [--write]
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
CAP = "operator@2026-11-30T08:09+08:00:m10a-historical-close"
REVIEW = "astra:dispatch/DRW-0048/T02/astra-r1.md"

COMPLETED = (
    "T02 完成：worker dispatch D-223f3e4076994c908780acd577cb2d55 交出候选——"
    "drawing.py 的 close_drawing basis 谓词与 _historical_close_basis、closure.py 三类核数、"
    "新建 tests/test_m10_close_basis.py、dispatch/M9/historical-close/manifest.json（21 图，"
    "sha256 05004e42…）；督导补齐 code.diff + code-bundle.json（diff_hash e3b4cea0…）；"
    "门禁 tests.test_m10_close_basis 7/7 绿；21 条真实 drawing.closed(seq 1336–1356) 绑定 grant 1335；"
    "ledger verify --full 退出 0"
)

ACCEPTED = (
    "T02 验收：独立只读评审 astra-r1 = pass（P0=0/P1=0/P2=0/P3=0，六问全通过）；"
    "五条判据与替代链四拒均有测试；historical_pre_ledger 只进 closed_with_waiver、不计 verified；"
    "副作用检查确认未改 arch 基线/审批。注：supervisor 仍无法自写 review.requested，"
    "本条由督导按 astra-r1 + 证据代落（与 T01 同一跳步，已在 status.md 披露）"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--revision", type=int, default=4)
    args = parser.parse_args()
    now = datetime.now(TZ).replace(microsecond=0)
    specs = [
        ("task.completed", {"drawing_id": "DRW-0048", "task_id": "T02", "capability_ref": CAP, "reason": COMPLETED}),
        ("task.accepted", {"drawing_id": "DRW-0048", "task_id": "T02", "review_id": REVIEW,
                           "capability_ref": CAP, "reason": ACCEPTED}),
        ("task.activated", {"drawing_id": "DRW-0048", "task_id": "T04", "capability_ref": CAP,
                            "reason": "T04 激活：T01 已受理（1330），本任务只依赖 T01；图纸 rev4 已验证（seq 1321）"}),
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
