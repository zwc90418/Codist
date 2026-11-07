"""Supervisor-only: drop the REQ-100 review placeholder for PRD-0001 rev21."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, "src")

from codist import prd, review_placeholder  # noqa: E402

AT = "2026-11-07T14:42:00+08:00"


def main() -> int:
    block = prd.read_source("prd/PRD-0001.md")[1]
    digest = review_placeholder.artifact_hash("prd", block)
    data = review_placeholder.make_placeholder(
        "prd",
        block["prd_id"],
        block["revision"],
        digest,
        reason="评审机器化（review.jsonl / 17 码 / p0–p3）按 D4 顺延到 M6。rev21 相对 rev20 只做减法："
        "撤销 rev20 对六条既有验收的改写（会命中四张已收口图的 scope，而那些图证明不了新判据），"
        "新需求与锚点判定不变；内容已与操作员逐条确认，制品评审按占位处理，不冒充已评审。",
        target_milestone="M6",
        created_by="supervisor",
        at=AT,
    )
    findings = review_placeholder.validate_placeholder(
        data,
        expect={"kind": "prd", "id": block["prd_id"], "rev": block["revision"], "hash": digest},
    )
    if findings:
        print(findings)
        return 1
    print("wrote", review_placeholder.write_placeholder(".", data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
