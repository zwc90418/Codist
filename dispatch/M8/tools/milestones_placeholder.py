"""为 MILESTONES rev27（M8 计划）落占位：用工具自己的 make_placeholder 生成，不手写模板。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
sys.path.insert(0, str(ROOT / "src"))

from codist import milestones, review_placeholder  # noqa: E402
from codist.canonical import content_hash  # noqa: E402

DRAFT = ROOT / "docs" / "MILESTONES.draft.md"
REV = 27


def main() -> int:
    block, problems = milestones.parse_document(DRAFT.read_text(encoding="utf-8"))
    if block is None:
        print("parse problems:", problems[:3])
        return 1
    digest = content_hash(milestones.plan_document(block))
    record = review_placeholder.make_placeholder(
        "milestones",
        "MILESTONES",
        REV,
        digest,
        reason=(
            "M8 计划 rev27：M8/M9 双向置换（M8 = REQ-12/13/14/16/17 + 158..168，M9 = REQ-08/11 + 169），"
            "重钉 PRD rev37 与 ARCH rev29；需求归属已由 PRD rev37 与 ARCH rev29 的独立评审覆盖，"
            "计划本身待 M8 施工收口前补独立评审。"
        ),
        target_milestone="M8",
        created_by="supervisor",
        at="2026-11-23T09:00:00+08:00",
    )
    path = review_placeholder.write_placeholder(ROOT, record)
    print(f"wrote {path} rev={REV} hash={digest[:16]}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
