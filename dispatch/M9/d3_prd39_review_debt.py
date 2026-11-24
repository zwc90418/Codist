"""D3 收尾机制：PRD rev39 的占位 + 评审债登记。

占位的 ``artifact.hash`` 用注册门同一口径（``prd_hash``）。
债务表条目形状照抄 rev38/ARCH rev32 两条（REVIEW-DEBT.json items）。

用法：
    $env:PYTHONPATH="F:\\codist\\src"; py -X utf8 dispatch/M9/d3_prd39_review_debt.py --at 2026-11-25T02:35:00+08:00
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import canonical, prd_parse, review_placeholder  # noqa: E402

PRD = ROOT / "prd" / "PRD-0001.md"
DEBT = ROOT / "reviews" / "REVIEW-DEBT.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--at", default="2026-11-25T02:35:00+08:00")
    args = parser.parse_args(argv)

    block, findings = prd_parse.parse_document(PRD.read_text(encoding="utf-8"))
    if block is None or findings:
        print(f"PRD 机器块不可用：{findings}")
        return 2
    revision = block["revision"]
    digest = canonical.prd_hash(block)
    data = review_placeholder.make_placeholder(
        "prd", "PRD-0001", revision, digest,
        reason=(
            "rev39 新增 REQ-172…REQ-181 与 AC-198…AC-207（M9 督导运行时十条能力），"
            "M1–M8 已收口条款零改动、goal/out_of_scope/undecided 零改动；"
            "独立复核并入 M9 收口前一次性 astra 批次（与 R05-A..D、claims 迁移同批）。"
        ),
        target_milestone="M9",
        created_by="supervisor",
        at=args.at,
    )
    path = review_placeholder.write_placeholder(ROOT, data)
    print(f"placeholder {path} rev={revision} prd_hash={digest}")
    print(f"validate={review_placeholder.validate_placeholder(data)}")

    table = json.loads(DEBT.read_text(encoding="utf-8"))
    items = table["items"]
    if any(i["artifact"].get("id") == "PRD-0001" and i["artifact"].get("rev") == revision
           for i in items):
        print("债务表已有 rev39 条目，跳过")
        return 0
    items.append({
        "artifact": {"kind": "prd", "id": "PRD-0001", "rev": revision, "hash": digest},
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-31",
        "target_milestone": "M9",
        "reason": (
            f"rev39 占位注册：M9 十条需求（REQ-172…REQ-181）与十组验收由 M9 施工实测收敛，"
            f"证据链 dispatch/M9/PRD39/；独立复核并入 M9 收口前一次性 astra 批次后销账。"
            f"占位文件 reviews/PRD-0001.rev{revision}.placeholder.json。"
        ),
    })
    table["updated_at"] = args.at
    DEBT.write_text(
        json.dumps(table, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"债务表 {len(items)} 条（新增 rev{revision}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
