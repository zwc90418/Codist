"""Supervisor-only: placeholder for plan rev12 (MILESTONES)."""

from __future__ import annotations

import sys

sys.path.insert(0, "src")

from codist import milestones, review_placeholder  # noqa: E402
from codist.canonical import content_hash  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

AT = "2026-11-07T14:52:00+08:00"


def main() -> int:
    block = milestones.parse_document(
        open("docs/MILESTONES.draft.md", encoding="utf-8").read()
    )[0]
    events = list(Ledger(".").verified_events())
    revision = milestones.next_rev(events)
    digest = content_hash(milestones.plan_document(block))
    data = review_placeholder.make_placeholder(
        "milestones",
        "MILESTONES",
        revision,
        digest,
        reason="plan rev12 只把 PRD/ARCH pin 跟到 rev21/rev6；M5 = REQ-32 + 102…107、M6 = 15 条的划分不变。"
        "评审机器化按 D4 顺延 M6，本版按占位处理，不冒充已评审。",
        target_milestone="M6",
        created_by="supervisor",
        at=AT,
    )
    expect = {"kind": "milestones", "id": "MILESTONES", "rev": revision, "hash": digest}
    findings = review_placeholder.validate_placeholder(data, expect=expect)
    if findings:
        print(findings)
        return 1
    print("rev", revision, "wrote", review_placeholder.write_placeholder(".", data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
