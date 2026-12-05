"""T05 验收事件（督导代落）：task.completed + task.accepted。

用法：py -X utf8 dispatch/M10/accept-t05.py [--write]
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
REVIEW = "astra:dispatch/DRW-0048/T05/astra-r1.md"

COMPLETED = (
    "T05 完成（repair）：写集门区分 created / modified——治理内 modified 源文件缺失、读取失败或 UTF-8 "
    "解码失败均判 E_FIELD_OUT_OF_RANGE 并在 detail 点名相对路径；created 缺失仍按 0 行；治理范围与其余七项不变。"
    "新套件 tests/test_m10_preflight_margin.py 2/2；督导复跑预检 28/28、worker 入口 27/27、适配器 11/11、drawing check pass；"
    "写集恰为 D-01 doctor.py 与 D-02 新测试两条"
)

ACCEPTED = (
    "T05 验收：独立只读评审 astra-r1 = P0=0 / P1=0 / P2=1（detail 未点名不可读路径）；"
    "该 P2 与图纸 D-01「缺失或不可读即失败并点名」自相矛盾，故补 run2 修掉并新增 "
    "test_write_set_margin_names_unreadable_modified_source，督导实测 2/2 与三套零回归后受理。"
    "披露：本轮未再走第二次全量评审（改动仅两处字符串级），按「督导自证」收口。"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--revision", type=int, default=8)
    args = parser.parse_args()
    now = datetime.now(TZ).replace(microsecond=0)
    specs = [
        ("task.completed", {"drawing_id": "DRW-0048", "task_id": "T05", "capability_ref": CAP, "reason": COMPLETED}),
        ("task.accepted", {"drawing_id": "DRW-0048", "task_id": "T05", "review_id": REVIEW,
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
