"""Supervisor-only: drop the REQ-100 review placeholder for ARCH-0001 rev6."""

from __future__ import annotations

import sys

sys.path.insert(0, "src")

from codist import arch_schema, review_placeholder  # noqa: E402

AT = "2026-11-07T14:48:00+08:00"


def main() -> int:
    block = arch_schema.parse(open("arch/ARCH-0001.md", encoding="utf-8").read())[0]
    digest = review_placeholder.artifact_hash("arch", block)
    data = review_placeholder.make_placeholder(
        "arch",
        block["arch_id"],
        block["revision"],
        digest,
        reason="rev6 只把 PRD pin 从 rev20 跟到 rev21，模块/层/ADR/选型一律未动，没有产生新的架构决定；"
        "评审机器化按 D4 顺延到 M6，本版按占位处理，不冒充已评审。",
        target_milestone="M6",
        created_by="supervisor",
        at=AT,
    )
    expect = {"kind": "arch", "id": block["arch_id"], "rev": block["revision"], "hash": digest}
    findings = review_placeholder.validate_placeholder(data, expect=expect)
    if findings:
        print(findings)
        return 1
    print("wrote", review_placeholder.write_placeholder(".", data), "hash", digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
