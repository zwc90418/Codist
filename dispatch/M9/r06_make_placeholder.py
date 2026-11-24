"""R06 机器动作：为 MILESTONES 下一版落一条规范占位。

占位里的 ``artifact.hash`` 必须等于注册门算出的那一份：
``milestones.confirm`` 用 ``sha256_hex(canonical_bytes(plan_document(block)))``（事件里的
``plan_digest``），不是草案机器块的 ``content_hash``。

用法：
    $env:PYTHONPATH="F:\\codist\\src"; py -X utf8 dispatch/M9/r06_make_placeholder.py --at 2026-11-25T01:47:00+08:00
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import canonical, milestones, review_placeholder  # noqa: E402

DRAFT = ROOT / "docs" / "MILESTONES.draft.md"
AT = "2026-11-25T01:47:00+08:00"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--at", default=AT)
    args = parser.parse_args(argv)

    text = DRAFT.read_text(encoding="utf-8")
    block, findings = milestones.parse_document(text)
    if not block or findings:
        print(f"草案机器块不可用：{findings}")
        return 2
    plan = milestones.plan_document(block)
    digest = canonical.sha256_hex(canonical.canonical_bytes(plan))
    events = milestones.Ledger(ROOT).verified_events()
    revision = milestones.next_rev(events)
    data = review_placeholder.make_placeholder(
        "milestones", "MILESTONES", revision, digest,
        reason=(
            "M8C 立项（PRD rev38 / ARCH rev32）后补钉计划：plan.milestones.json 的 arch pin "
            "仍停在 rev29，且 rev38 之后没有 milestones.confirmed（最后一条 seq327 是 prd_rev37）。"
            "本版只把 arch pin 同步到 rev32 并重确认，M9 行不改；M9 里程碑细化在 PRD rev39 之后另行升版。"
        ),
        target_milestone="M9",
        created_by="supervisor",
        at=args.at,
    )
    path = review_placeholder.write_placeholder(ROOT, data)
    print(f"written {path} rev={revision} plan_digest={digest}")
    print(f"validate={review_placeholder.validate_placeholder(data)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
