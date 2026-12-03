"""DRW-0056 rev2 前置：占位 + repair_amend 授权 + ARCH 临时模块登记。

用法：
  py -X utf8 dispatch/M10/apply-0056-rev2.py --dry
  py -X utf8 dispatch/M10/apply-0056-rev2.py --write
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from codist import review_placeholder  # noqa: E402
from codist.declarations import drawing_hash  # noqa: E402
from codist.drawing_parse import parse_document  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CAND = ROOT / "dispatch" / "M10" / "DRW-0056.rev2.md"
AUTH = "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev2"
AUTH_ARCH = "operator@2026-12-03T23:56+08:00:m10b-succession#DRW-0056-rev2-arch"
REASON = (
    "repair_amend: DRW-0056 rev2 为 R31 复审后的 repair 结算——T02 拆出 doc_snapshot/doc_delta、"
    "review_store 补入写集、doc_review 回落 400、review_checks 回落 1817；"
    "T02 交付的 AC-235 四条门级用例补入 tests/test_doc_review_run.py；"
    "督导凭操作员 2026-12-03 交接承继授权代签（dispatch/M10/T02-decision-a.md）。"
)
SCOPE_NOTE = (
    "T02 单读会话与 S4 证明拆分；R31 的 9 项与 2 项潜伏缺陷修复"
)


def iso_now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    block, probs = parse_document(CAND.read_text(encoding="utf-8"))
    assert block is not None and not probs, probs
    digest = drawing_hash(block)
    now = iso_now()
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    arch_rev = next(
        (e["payload"]["arch"]["revision"] if isinstance(e["payload"].get("arch"), dict) else e["payload"].get("revision")
         for e in reversed(events) if e["type"] == "arch.registered"),
        None,
    )
    plan = {
        "drawing_hash": digest,
        "placeholder": review_placeholder.placeholder_path(ROOT, "DRW-0056", 2).as_posix(),
        "grant": {"authorization": AUTH, "revision": 2},
        "provisional": [("doc_snapshot", "service"), ("doc_delta", "service")],
        "arch_rev": arch_rev,
        "at": now,
    }
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    if not args.write:
        print("preview only; add --write")
        return 0

    placeholder = review_placeholder.make_placeholder(
        "drawing", "DRW-0056", 2, digest,
        reason="repair：T02 拆模块与写集结算（R31 P1 修复的施工前置）",
        target_milestone="M10B",
        created_by="supervisor",
        at=now,
    )
    review_placeholder.write_placeholder(ROOT, placeholder)
    print("placeholder written")

    ledger.append(
        "grant.recorded",
        {"id": "codist.supervisor", "role": "supervisor"},
        {"kind": "drawing", "id": "DRW-0056", "rev": 2},
        {
            "object": {"kind": "drawing", "id": "DRW-0056", "revision": 2},
            "reason": REASON,
            "expires_at": "2026-12-31T23:59:59+08:00",
            "authorization": AUTH,
        },
        at=now,
    )
    print("grant recorded", AUTH)

    if arch_rev is not None:
        for module, layer in (("doc_snapshot", "service"), ("doc_delta", "service")):
            ledger.append(
                "arch.module.provisional",
                {"id": "codist.supervisor", "role": "supervisor"},
                {"kind": "arch", "id": "ARCH-0001", "rev": arch_rev},
                {"module": module, "layer": layer,
                 "reason": f"DRW-0056/T02 rev2：{module} 为 S4 单读会话/证明的独立 service 模块；收口时随 ARCH 升版正式登记。{SCOPE_NOTE}"},
                at=now,
            )
            print("provisional", module, layer, "arch rev", arch_rev)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
