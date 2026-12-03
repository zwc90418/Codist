"""DRW-0056 rev3 前置：占位 + repair_amend 授权 + doc_facts 临时模块登记。

用法：py -X utf8 dispatch/M10/apply-0056-rev3.py --write
"""
from __future__ import annotations

import argparse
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
CAND = ROOT / "dispatch" / "M10" / "DRW-0056.rev3.md"
AUTH = "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev3"
REASON = (
    "repair_amend: DRW-0056 rev3 按独立调查 investigation-0056-structural-result 的模块图，"
    "新增 doc_facts.py（无 I/O 的机器事实派生）入 T02 写集；R33 要把取数权与判定权分离、"
    "切断 milestones 依赖环、用 AST 规则把单读不变量变成红灯。督导凭操作员承继授权代签。"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    block, probs = parse_document(CAND.read_text(encoding="utf-8"))
    assert block is not None and not probs, probs
    digest = drawing_hash(block)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    arch_rev = next(
        (e["payload"].get("revision") if isinstance(e["payload"].get("arch"), dict) is False else e["payload"]["arch"].get("revision")
         for e in reversed(events) if e["type"] == "arch.registered"),
        None,
    )
    print(json.dumps({"hash": digest, "arch_rev": arch_rev, "at": now}, ensure_ascii=False))
    if not args.write:
        print("preview only")
        return 0
    placeholder = review_placeholder.make_placeholder(
        "drawing", "DRW-0056", 3, digest,
        reason="repair：R33 按调查模块图新增 doc_facts，切断事实旁路与 milestones 依赖环（施工前置）",
        target_milestone="M10B", created_by="supervisor", at=now,
    )
    review_placeholder.write_placeholder(ROOT, placeholder)
    ledger.append(
        "grant.recorded",
        {"id": "codist.supervisor", "role": "supervisor"},
        {"kind": "drawing", "id": "DRW-0056", "rev": 3},
        {"object": {"kind": "drawing", "id": "DRW-0056", "revision": 3},
         "reason": REASON, "expires_at": "2026-12-31T23:59:59+08:00", "authorization": AUTH},
        at=now,
    )
    if arch_rev is not None:
        ledger.append(
            "arch.module.provisional",
            {"id": "codist.supervisor", "role": "supervisor"},
            {"kind": "arch", "id": "ARCH-0001", "rev": arch_rev},
            {"module": "doc_facts", "layer": "service",
             "reason": "DRW-0056/T02 rev3：无 I/O 的机器事实派生模块（PRD 影响面、ARCH 候选、里程碑 to_state、计划投影）；ARCH 登记随 rev70 收口。"},
            at=now,
        )
    print("written placeholder + grant + provisional")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
