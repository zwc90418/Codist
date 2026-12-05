import json
from pathlib import Path
from codist import milestones, review_placeholder
root = Path(r"F:\codist")
p = root / "docs" / "MILESTONES.draft.md"
block, findings = milestones.parse_document(p.read_text(encoding="utf-8"))
assert not findings, findings
digest = milestones.content_hash(milestones.plan_document(block))
print("digest", digest)
record = review_placeholder.make_placeholder(
    "milestones", "MILESTONES", 24, digest,
    reason=("C8-D：ARCH rev21 注册（层图与归层修正、钉 PRD rev34）后，里程碑计划只换 prd/arch pin；"
            "10 个里程碑的 REQ 集合、映射与 scale_hint 不变，内容评审见 MILESTONES.rev23.review.json。"),
    target_milestone="M6",
    created_by="supervisor",
    at="2026-11-19T18:20:00+08:00",
)
out = review_placeholder.placeholder_path(root, "MILESTONES", 24)
out.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("wrote", out)
