"""DRW-0056 rev4 前置：占位 + repair_amend 授权 + doc_materials 临时模块登记。"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from codist import review_placeholder  # noqa: E402
from codist.declarations import drawing_hash  # noqa: E402
from codist.drawing_parse import parse_document  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CAND = ROOT / "dispatch" / "M10" / "DRW-0056.rev4.md"
AUTH = "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev4"
REASON = (
    "repair_amend: R33 阻塞报告实测 doc_snapshot 642 行超 400 硬顶；rev4 把材料视图拆到 doc_materials.py，"
    "四个新模块均 ≤400、零语句分号；review_checks 按硬锚 1817 执行。督导凭操作员承继授权代签。"
)


def main() -> int:
    block, probs = parse_document(CAND.read_text(encoding="utf-8"))
    assert block is not None and not probs, probs
    digest = drawing_hash(block)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    arch_rev = next((e["payload"].get("revision") for e in reversed(events) if e["type"] == "arch.registered"), None)
    print(json.dumps({"hash": digest, "arch_rev": arch_rev, "at": now}, ensure_ascii=False))
    review_placeholder.write_placeholder(ROOT, review_placeholder.make_placeholder(
        "drawing", "DRW-0056", 4, digest,
        reason="repair：R33 预算阻塞后按实测拆 doc_materials，保持 400 硬顶",
        target_milestone="M10B", created_by="supervisor", at=now,
    ))
    ledger.append(
        "grant.recorded",
        {"id": "codist.supervisor", "role": "supervisor"},
        {"kind": "drawing", "id": "DRW-0056", "rev": 4},
        {"object": {"kind": "drawing", "id": "DRW-0056", "revision": 4},
         "reason": REASON, "expires_at": "2026-12-31T23:59:59+08:00", "authorization": AUTH},
        at=now,
    )
    if arch_rev is not None:
        ledger.append(
            "arch.module.provisional",
            {"id": "codist.supervisor", "role": "supervisor"},
            {"kind": "arch", "id": "ARCH-0001", "rev": arch_rev},
            {"module": "doc_materials", "layer": "service",
             "reason": "DRW-0056/T02 rev4：材料视图（图纸候选/归档、上游摘录、跨图 pin、正文区间索引），只收已读字节、无 I/O；ARCH 登记随 rev70 收口。"},
            at=now,
        )
    print("written placeholder + grant + provisional")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
