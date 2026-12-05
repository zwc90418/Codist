"""Follow the rev32 split with registered pins and add REQ-202 only to M10B."""

from __future__ import annotations

import json
import re
from pathlib import Path

from codist import arch_schema, milestones, prd
from codist.canonical import prd_hash

ROOT = Path(__file__).resolve().parents[2]
DRAFT = ROOT / "docs/MILESTONES.draft.md"
PREVIOUS = ROOT / "run/m10/MILESTONES.rev34.md"


def main() -> None:
    original = DRAFT.read_bytes()
    text = original.decode("utf-8")
    block, findings = milestones.parse_document(text)
    if findings or block is None or (block["prd"]["rev"], block["arch"]["rev"]) != (50, 51):
        raise SystemExit(f"预期 rev34 草案钉 PRD rev50 / ARCH rev51：{findings}")
    previous_plan = json.loads((ROOT / "docs/plan.milestones.json").read_text(encoding="utf-8"))
    if milestones.plan_document(block) != previous_plan or PREVIOUS.exists():
        raise SystemExit("草案与已确认 rev34 计划不一致，或历史草案已存在")
    scale = block["scale_hint"]
    if (scale["target"], scale["derived_count"], len(block["milestones"])) != (15, 15, 15):
        raise SystemExit("不允许改 15 个里程碑的规模口径")

    prd_block, prd_findings = prd.read_document(ROOT / "prd/PRD-0001.md")
    arch_block, arch_findings = arch_schema.parse((ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8"))
    if prd_findings or arch_findings or prd_block is None or arch_block is None:
        raise SystemExit(f"上游制品不可读：{prd_findings}, {arch_findings}")
    if (prd_block["revision"], arch_block["revision"]) != (51, 52):
        raise SystemExit("预期 PRD rev51 / ARCH rev52")
    block["prd"] = {"id": prd_block["prd_id"], "rev": 51, "hash": prd_hash(prd_block)}
    block["arch"] = {"id": arch_block["arch_id"], "rev": 52, "hash": arch_schema.content_digest(arch_block)}

    stages = {row["id"]: row for row in block["milestones"]}
    if tuple(len(stages[stage]["req_refs"]) for stage in ("M10A", "M10B", "M10C")) != (10, 4, 6):
        raise SystemExit("M10A/B/C 原始 REQ 分配不是 10/4/6")
    if any("REQ-202" in row["req_refs"] for row in stages.values()):
        raise SystemExit("REQ-202 已分配")
    stage_b = stages["M10B"]
    stage_b["req_refs"].append("REQ-202")
    stage_b["to_state"] += "；REQ-187 的 M10B 实现任务落地并注册后切换一般注册门；仅本段交付跨派发 delta 前报"
    all_refs = [ref for row in stages.values() for ref in row["req_refs"]]
    if len(all_refs) != 202 or set(all_refs) != {row["req_id"] for row in prd_block["requirements"]}:
        raise SystemExit("计划没有唯一覆盖 202 条 REQ")
    scale["rationale"] = (
        "202 条 REQ / 228 条 AC / 15 个里程碑，拓扑沿用 rev34。"
        "M10A 保持 10 条（含正式验收 REQ-182），M10B 五条（原四条加 REQ-202），M10C 保持六条；"
        "A/C 合计 16 条不变，A/B/C 合计 21 条，其中 REQ-183…REQ-202 是 20 条 M10 新需求。"
    )

    match = re.search(r"```codist-milestones\n.*?\n```", text, re.S)
    if match is None:
        raise SystemExit("找不到当前有效的机器块")
    section = (
        "## rev35（2026-11-29）：钉 PRD rev51 / ARCH rev52；REQ-202 仅归 M10B\n\n"
        "保持 15 个里程碑及既有依赖；M10A 10 条、M10B 5 条、M10C 6 条。REQ-187 的一般注册门在 M10B 实现任务落地并注册后切换，REQ-202 不进 M10A 或首图。"
        "旧机器块逐字留在 `run/m10/MILESTONES.rev33.md`；本草案只保留一个有效机器块。\n\n"
    )
    payload = json.dumps(block, ensure_ascii=False, indent=2)
    updated = text[:match.start()] + section + "```codist-milestones\n" + payload + "\n```" + text[match.end():]
    PREVIOUS.write_bytes(original)
    DRAFT.write_text(updated, encoding="utf-8", newline="\n")
    print("rev35 草案已写入：15 个里程碑；M10A/B/C = 10/5/6")


if __name__ == "__main__":
    main()
