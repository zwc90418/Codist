import json
from pathlib import Path

from codist import review_placeholder
from codist.arch_schema import content_digest, parse as parse_arch
from codist.canonical import prd_hash
from codist.declarations import drawing_hash
from codist.drawing_parse import parse_document as parse_drawing
from codist.milestones import content_hash, parse_document as parse_milestones, plan_document
from codist.prd_parse import parse_document as parse_prd

AT = "2026-11-22T09:12:00+08:00"
CAP = "operator@2026-11-22T09:00+08:00:M7B-T0-A"


def replace_fence(text: str, block: dict, fence: str) -> str:
    lines = text.splitlines(keepends=True)
    opening = next(i for i, line in enumerate(lines) if line.strip() == fence)
    closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
    body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
    return "".join(lines[: opening + 1]) + body + "".join(lines[closing:])


# PRD
prd_path = Path("prd/PRD-0001.md")
prd_text = prd_path.read_text(encoding="utf-8")
prd_block, _ = parse_prd(prd_text)
prd_placeholder = review_placeholder.make_placeholder(
    "prd", "PRD-0001", 35, prd_hash(prd_block),
    reason="T0 草稿已按 T0-FIX 修完 P1，但 astra r2 复审尚未落盘；先按开发期授权注册，评审债在 T0 复审时清偿。",
    target_milestone="M7B", created_by="supervisor", at=AT,
)
review_placeholder.write_placeholder(".", prd_placeholder)

# ARCH
arch_path = Path("arch/ARCH-0001.md")
arch_text = arch_path.read_text(encoding="utf-8")
arch_block, arch_findings = parse_arch(arch_text)
assert arch_block is not None and not arch_findings, arch_findings
arch_digest = content_digest(arch_block)
arch_block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": CAP,
    "reason": "M7B T0：按操作员 2026-11-22 授权 A 注册 ARCH rev26（6 个 planned 模块、ADR-018、PRD rev35 pin）。",
}
arch_path.write_text(replace_fence(arch_text, arch_block, "```codist-arch"), encoding="utf-8", newline="\n")
review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
    "arch", "ARCH-0001", 26, arch_digest,
    reason="T0 ARCH rev26 先随 T0 注册，astra 独立复审待 T0 复审轮完成。",
    target_milestone="M7B", created_by="supervisor", at=AT,
))

# Milestones
ms_path = Path("docs/MILESTONES.draft.md")
ms_text = ms_path.read_text(encoding="utf-8")
ms_block, ms_findings = parse_milestones(ms_text)
assert ms_block is not None and not ms_findings, ms_findings
ms_digest = content_hash(plan_document(ms_block))
review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
    "milestones", "MILESTONES", 25, ms_digest,
    reason="M7B 计划确认随 T0 注册；计划评审与 T0 复审同轮清偿。",
    target_milestone="M7B", created_by="supervisor", at=AT,
))

# Drawing
drw_path = Path("drawings/DRW-0022.md")
drw_text = drw_path.read_text(encoding="utf-8")
drw_block, drw_findings = parse_drawing(drw_text)
assert drw_block is not None and not drw_findings, drw_findings
drw_digest = drawing_hash(drw_block)
drw_block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": CAP,
    "drawing_hash": drw_digest,
}
drw_path.write_text(replace_fence(drw_text, drw_block, "```codist-drawing"), encoding="utf-8", newline="\n")
review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
    "drawing", "DRW-0022", 1, drw_digest,
    reason="DRW-0022 rev1 随 T0 注册；astra 独立复审与真干跑在 T0 复审轮完成前登记为评审债。",
    target_milestone="M7B", created_by="supervisor", at=AT,
))

print("prd", prd_hash(prd_block))
print("arch", arch_digest)
print("milestones", ms_digest)
print("drawing", drw_digest)
