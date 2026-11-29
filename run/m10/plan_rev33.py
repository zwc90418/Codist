"""Follow plan_rev32.py by changing only the two registered upstream pins."""

from __future__ import annotations

import json
import re
from pathlib import Path

from codist import arch_schema, milestones, prd
from codist.canonical import prd_hash

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / "docs/MILESTONES.draft.md"
PREVIOUS = ROOT / "run/m10/MILESTONES.rev32.md"


def main() -> None:
    original = DRAFT.read_bytes()
    text = original.decode("utf-8")
    block, findings = milestones.parse_document(text)
    if findings or block is None or (block["prd"]["rev"], block["arch"]["rev"]) != (48, 49):
        raise SystemExit(f"预期 rev32 草案钉 PRD rev48 / ARCH rev49：{findings}")
    previous_plan = json.loads((ROOT / "docs/plan.milestones.json").read_text(encoding="utf-8"))
    if milestones.plan_document(block) != previous_plan or PREVIOUS.exists():
        raise SystemExit("草案与已确认 rev32 计划不一致，或历史草案已存在")
    scale = block["scale_hint"]
    if (scale["target"], scale["derived_count"], len(block["milestones"])) != (15, 15, 15):
        raise SystemExit("不允许改 15 个里程碑的规模口径")

    prd_block, prd_findings = prd.read_document(ROOT / "prd/PRD-0001.md")
    arch_block, arch_findings = arch_schema.parse((ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8"))
    if prd_findings or arch_findings or prd_block is None or arch_block is None:
        raise SystemExit(f"上游制品不可读：{prd_findings}, {arch_findings}")
    if (prd_block["revision"], arch_block["revision"]) != (49, 50):
        raise SystemExit("预期 PRD rev49 / ARCH rev50")
    block["prd"] = {"id": prd_block["prd_id"], "rev": 49, "hash": prd_hash(prd_block)}
    block["arch"] = {"id": arch_block["arch_id"], "rev": 50, "hash": arch_schema.content_digest(arch_block)}

    match = re.search(r"```codist-milestones\n.*?\n```", text, re.S)
    if match is None:
        raise SystemExit("找不到当前有效的机器块")
    section = (
        "## rev33（2026-11-29）：仅跟 PRD rev49 / ARCH rev50 pin\n\n"
        "M10A/B/C 及历史里程碑的 REQ 分配、依赖、起止状态和规模提示均沿用 rev32，仍为 15 个里程碑。"
        "旧机器块逐字留在 `run/m10/MILESTONES.rev32.md`；本草案只保留一个有效机器块。\n\n"
    )
    payload = json.dumps(block, ensure_ascii=False, indent=2)
    updated = text[:match.start()] + section + "```codist-milestones\n" + payload + "\n```" + text[match.end():]
    PREVIOUS.write_bytes(original)
    DRAFT.write_text(updated, encoding="utf-8", newline="\n")
    print("rev33 草案已写入：15 个里程碑，只改 PRD 与 ARCH pin")


if __name__ == "__main__":
    main()
