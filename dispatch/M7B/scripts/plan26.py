import json
from pathlib import Path

from codist import review_placeholder
from codist.milestones import content_hash, parse_document, plan_document

p = Path("docs/MILESTONES.draft.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_document(text)
assert block is not None and not findings, findings
block["prd"] = {
    "id": "PRD-0001",
    "rev": 36,
    "hash": "8569d3809638e5e13707e2a415d75ad3d8ae387ca0cbba792fa90a4c662b84bf",
}
block["arch"] = {
    "id": "ARCH-0001",
    "rev": 27,
    "hash": "ffb76a232169538a1b8389e3340bc3ba7a175fd42b1d705bef007848435a6930",
}
lines = text.splitlines(keepends=True)
opening = next(i for i, line in enumerate(lines) if line.strip() == "```codist-milestones")
closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
p.write_text("".join(lines[: opening + 1]) + body + "".join(lines[closing:]), encoding="utf-8", newline="\n")
digest = content_hash(plan_document(block))
review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
    "milestones", "MILESTONES", 26, digest,
    reason="M7B 计划 rev26 只重钉 PRD36/ARCH27；独立评审待 T0 复审轮。",
    target_milestone="M7B", created_by="supervisor", at="2026-11-22T10:05:00+08:00",
))
print(digest)
