"""督导补记 task.* 生命周期事件（M9a 引导期用；T02 落地后交回工具）。

用法（默认只打印，不写账本；加 --write 才落）::

    py -X utf8 dispatch/M9/ledger_task_event.py --type task.activated \
        --drawing-id DRW-0025 --task-id T01 --reason "..." --at 2026-11-25T10:50:00+08:00

形状取自账本里既有的 7 条 ``task.activated``：``actor={id: codist.supervisor,
role: supervisor}``、``object={kind: task, id: <DRW>/<T>, rev: <图纸 rev>}``、
payload 只放 ``drawing_id`` / ``task_id``（可选 ``commit`` / ``review_id`` /
``capability_ref`` / ``reason``）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.ledger_store import Ledger  # noqa: E402

SHAPES = {
    "task.activated": ("drawing_id", "task_id", "capability_ref", "reason"),
    "task.completed": ("drawing_id", "task_id", "commit", "capability_ref", "reason"),
    "task.accepted": ("drawing_id", "task_id", "review_id", "capability_ref", "reason"),
    # 2026-11-27 补：图级激活。amend 升版后活动图引脚仍钉在旧 rev，督导第一个 tick 就判
    # 「active drawing does not match the verified next route」并停机；这张图必须由一条
    # drawing.activated 显式翻到新 rev（payload 只允许 {"drawing": {"id","rev"}}）。
    "drawing.activated": ("drawing_id", "revision"),
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--type", required=True, choices=sorted(SHAPES))
    parser.add_argument("--drawing-id", required=True)
    parser.add_argument("--task-id", default="")
    parser.add_argument("--revision", type=int, default=1)
    parser.add_argument("--commit", default="")
    parser.add_argument("--review-id", default="")
    parser.add_argument("--capability-ref", default="")
    parser.add_argument("--reason", default="")
    parser.add_argument("--at", required=True)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args()
    if args.type != "drawing.activated" and not args.task_id:
        parser.error("--task-id is required for task.* events")

    payload = {"drawing_id": args.drawing_id, "task_id": args.task_id}
    for key, value in (("commit", args.commit), ("review_id", args.review_id),
                       ("capability_ref", args.capability_ref), ("reason", args.reason)):
        if value:
            payload[key] = value

    if args.type == "drawing.activated":
        event = {
            "type": args.type,
            "actor": {"id": "codist.supervisor", "role": "supervisor"},
            "object": {"kind": "drawing", "id": args.drawing_id, "rev": args.revision},
            "payload": {"drawing": {"id": args.drawing_id, "rev": args.revision}},
            "at": args.at,
        }
        print(json.dumps(event, ensure_ascii=False, indent=2))
        if not args.write:
            print("（dry-run；加 --write 才落账本）")
            return 0
        ledger = Ledger(args.root)
        with ledger.locked():
            written = ledger.append(args.type, event["actor"], event["object"], event["payload"], at=args.at, locked=True)
        print(f"已写 {written['type']} seq={written['seq']}")
        return 0

    event = {
        "type": args.type,
        "actor": {"id": "codist.supervisor", "role": "supervisor"},
        "object": {"kind": "task", "id": f"{args.drawing_id}/{args.task_id}", "rev": args.revision},
        "payload": payload,
        "at": args.at,
    }
    print(json.dumps(event, ensure_ascii=False, indent=2))
    if not args.write:
        print("（dry-run；加 --write 才落账本）")
        return 0

    ledger = Ledger(args.root)
    with ledger.locked():
        written = ledger.append(args.type, event["actor"], event["object"], payload, at=args.at, locked=True)
    print(f"已写 {written['type']} seq={written['seq']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
