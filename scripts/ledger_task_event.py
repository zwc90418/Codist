"""Preview a supervisor lifecycle event and direct write requests to its authority."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from codist.ledger_store import Ledger, LedgerError  # noqa: E402
from codist.ledger_time_view import EventTimeError, visible_prefix  # noqa: E402

EVENT_TYPES = ("drawing.activated", "task.accepted", "task.activated", "task.completed")
ACTOR = {"id": "codist.supervisor", "role": "supervisor"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--type", required=True, choices=EVENT_TYPES)
    parser.add_argument("--drawing-id", required=True)
    parser.add_argument("--task-id", default="")
    parser.add_argument("--revision", type=int, default=1)
    parser.add_argument("--commit", default="")
    parser.add_argument("--review-id", default="")
    parser.add_argument("--capability-ref", default="")
    parser.add_argument("--reason", default="")
    parser.add_argument("--at")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)

    if args.type == "drawing.activated":
        if args.write:
            parser.error("use codist.dispatch activate to write drawing.activated")
        obj = {"kind": "drawing", "id": args.drawing_id, "rev": args.revision}
        payload = {"drawing": {"id": args.drawing_id, "rev": args.revision}}
    else:
        if args.type == "task.accepted" and args.write:
            parser.error("use codist.submit.accept_code with a verified review and worker receipt")
        if args.type == "task.completed" and args.write:
            parser.error("use the supervisor submission flow with a verified worker receipt and gates")
        if not args.task_id:
            parser.error("--task-id is required for task.* events")
        obj = {"kind": "task", "id": f"{args.drawing_id}/{args.task_id}", "rev": args.revision}
        payload = {"drawing_id": args.drawing_id, "task_id": args.task_id}
        for field in ("commit", "review_id", "capability_ref", "reason"):
            if value := getattr(args, field):
                payload[field] = value

    event = {"type": args.type, "actor": ACTOR, "object": obj, "payload": payload}
    if not args.write:
        print(json.dumps(event | {"at": args.at}, ensure_ascii=False, indent=2))
        print("（dry-run；写入请使用对应的督导入口）")
        return 0

    try:
        visible_prefix(Ledger(args.root).verified_events(), None)
    except EventTimeError as exc:
        print(f"{exc.code}: {exc.path}: {exc.message}", file=sys.stderr)
        print("fix: 核对历史事件的原始带时区时刻，并交督导处理账本恢复。", file=sys.stderr)
        return 2
    except LedgerError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 2
    print("E_FIELD_OUT_OF_RANGE: use the supervisor task selection flow to write task.activated", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
