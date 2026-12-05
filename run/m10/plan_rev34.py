"""Follow plan_rev33.py by changing only the two registered upstream pins."""

from __future__ import annotations

import json
import re
from pathlib import Path

from codist import arch_schema, milestones, prd
from codist.canonical import prd_hash

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / "docs/MILESTONES.draft.md"
PREVIOUS = ROOT / "run/m10/MILESTONES.rev33.md"


def main() -> None:
    original = DRAFT.read_bytes()
    text = original.decode("utf-8")
    block, findings = milestones.parse_document(text)
    if findings or block is None or (block["prd"]["rev"], block["arch"]["rev"]) != (49, 50):
        raise SystemExit(f"预期 rev33 草案钉 PRD rev49 / ARCH rev50：{findings}")
    previous_plan = json.loads((ROOT / "docs/plan.milestones.json").read_text(encoding="utf-8"))
    if milestones.plan_document(block) != previous_plan or PREVIOUS.exists():
        raise SystemExit("草案与已确认 rev33 计划不一致，或历史草案已存在")
    scale = block["scale_hint"]
    if (scale["target"], scale["derived_count"], len(block["milestones"])) != (15, 15, 15):
        raise SystemExit("不允许改 15 个里程碑的规模口径")

    prd_block, prd_findings = prd.read_document(ROOT / "prd/PRD-0001.md")
    arch_block, arch_findings = arch_schema.parse((ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8"))
    if prd_findings or arch_findings or prd_block is None or arch_block is None:
        raise SystemExit(f"上游制品不可读：{prd_findings}, {arch_findings}")
    if (prd_block["revision"], arch_block["revision"]) != (50, 51):
        raise SystemExit("预期 PRD rev50 / ARCH rev51")
    block["prd"] = {"id": prd_block["prd_id"], "rev": 50, "hash": prd_hash(prd_block)}
    block["arch"] = {"id": arch_block["arch_id"], "rev": 51, "hash": arch_schema.content_digest(arch_block)}

    match = re.search(r"```codist-milestones\n.*?\n```", text, re.S)
    if match is None:
        raise SystemExit("找不到当前有效的机器块")
    section = (
        "## rev34（2026-11-29）：仅跟 PRD rev50 / ARCH rev51 pin\n\n"
        "M10A/B/C 及历史里程碑的 REQ 分配、依赖、起止状态和规模提示均沿用 rev33，仍为 15 个里程碑。"
        "旧机器块逐字留在 `run/m10/MILESTONES.rev33.md`；本草案只保留一个有效机器块。\n\n"
    )
    payload = json.dumps(block, ensure_ascii=False, indent=2)
    updated = text[:match.start()] + section + "```codist-milestones\n" + payload + "\n```" + text[match.end():]
    PREVIOUS.write_bytes(original)
    DRAFT.write_text(updated, encoding="utf-8", newline="\n")
    print("rev34 草案已写入：15 个里程碑，只改 PRD 与 ARCH pin")


if __name__ == "__main__":
    main()
