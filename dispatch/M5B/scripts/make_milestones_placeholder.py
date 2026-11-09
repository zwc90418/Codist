"""生成 MILESTONES rev20 占位（hash 与 milestones.confirm 的 review gate 同口径）。"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist import milestones, review_placeholder  # noqa: E402
from codist.canonical import content_hash  # noqa: E402

DRAFT = ROOT / "docs" / "MILESTONES.draft.md"


def main() -> int:
    text = DRAFT.read_text(encoding="utf-8")
    block, findings = milestones.parse_document(text)
    assert block is not None and not findings, findings
    digest = content_hash(milestones.plan_document(block))
    placeholder = review_placeholder.make_placeholder(
        "milestones", "MILESTONES", 20, digest,
        reason="rev20 新增 M5B 修复轮（REQ-117…123）、PRD rev29 / ARCH rev15 重钉；M6 的 review 范围未改。",
        target_milestone="M5B",
        created_by="supervisor",
        at="2026-11-09T20:16:00+08:00",
    )
    path = review_placeholder.write_placeholder(ROOT, placeholder)
    print("milestones hash", digest, "->", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
