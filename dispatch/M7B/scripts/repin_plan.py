import json
from pathlib import Path

from codist import review_placeholder
from codist.milestones import content_hash, parse_document, plan_document

p = Path("docs/MILESTONES.draft.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_document(text)
assert block is not None and not findings, findings
block["arch"]["hash"] = "63306bb512c99b58ebdeceec16cc4b734134182cf26d60c51c637e3267244893"
lines = text.splitlines(keepends=True)
opening = next(i for i, line in enumerate(lines) if line.strip() == "```codist-milestones")
closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
p.write_text("".join(lines[: opening + 1]) + body + "".join(lines[closing:]), encoding="utf-8", newline="\n")
digest = content_hash(plan_document(block))
review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
    "milestones", "MILESTONES", 25, digest,
    reason="M7B 计划确认随 T0 注册；计划评审与 T0 复审同轮清偿。",
    target_milestone="M7B", created_by="supervisor", at="2026-11-22T09:40:00+08:00",
))
print(digest)
