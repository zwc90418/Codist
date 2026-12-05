"""T03 验收事件（督导代落）：task.completed + task.accepted。

用法：py -X utf8 dispatch/M10/accept-t03.py [--write]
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
REVIEW = "astra:dispatch/DRW-0048/T03/astra-r3.md"

COMPLETED = (
    "T03 完成：六轮施工 + 图纸 rev8/rev9/rev10/rev12 四次扩写集（worker → ledger_shapes → supervisor_converge → ledger_core → ledger_store）。"
    "交付：flow_model 的 BLOCK_CODE_TABLE@2 第九码、supervisor_judge 的重派裁决（受理终态按图/任务、简报按已核验事件）、"
    "worker 入口守卫（拒历史 fallback / 终结核验 / 复用 guard_dispatch 的档四判据）、ledger_shapes 的版本+码校验、"
    "ledger_core 验链按真实封套 kind、ledger_store 写入端 scope 一致性、重派清单（9 项数组）。"
    "督导复跑：重派 13/13、worker 入口 27/27、预检 28/28、适配器 11/11、ledger_core 17/17、"
    "event_payload_shapes 18/18、supervisor_converge 14/14、worker_contract 182/182（1 既有 skip）；drawing check 0；写集 9 条"
)

ACCEPTED = (
    "T03 验收：独立只读评审链 astra-r1(fail,P1=3/P2=2) → r2(fail,P0=0/P1=3) → r3(fail,P0=0/P1=1)；"
    "r3 唯一 P1（verify_chain 未传真实封套 kind，错封套记录仍会被 verified_events 交付）由 run6 修掉，"
    "督导实测新用例（哈希完整但封套错 → E_SEGMENT_TAMPERED；task 封套正常交付）与八套件全绿后受理。"
    "披露：收口未等第 4 次全量评审（单点 1 行 + 1 用例），采用督导自证；如需，可后续补一次只读复核。"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--revision", type=int, default=12)
    args = parser.parse_args()
    now = datetime.now(TZ).replace(microsecond=0)
    specs = [
        ("task.completed", {"drawing_id": "DRW-0048", "task_id": "T03", "capability_ref": CAP, "reason": COMPLETED}),
        ("task.accepted", {"drawing_id": "DRW-0048", "task_id": "T03", "review_id": REVIEW,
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
