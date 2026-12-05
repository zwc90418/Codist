import json
from pathlib import Path

from codist import review_placeholder
from codist.declarations import drawing_hash
from codist.drawing_parse import parse_document

p = Path("drawings/DRW-0022.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_document(text)
assert block is not None and not findings, findings
block["prd"] = {
    "id": "PRD-0001",
    "rev": 36,
    "hash": "8569d3809638e5e13707e2a415d75ad3d8ae387ca0cbba792fa90a4c662b84bf",
}
block["architecture"]["arch"] = {
    "arch_id": "ARCH-0001",
    "revision": 27,
    "hash": "ffb76a232169538a1b8389e3340bc3ba7a175fd42b1d705bef007848435a6930",
}
digest = drawing_hash(block)
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-22T10:15:00+08:00",
    "capability_ref": "operator@2026-11-22T09:00+08:00:M7B-T0-A",
    "drawing_hash": digest,
}
lines = text.splitlines(keepends=True)
opening = next(i for i, line in enumerate(lines) if line.strip() == "```codist-drawing")
closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
p.write_text("".join(lines[: opening + 1]) + body + "".join(lines[closing:]), encoding="utf-8", newline="\n")
review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
    "drawing", "DRW-0022", 1, digest,
    reason="DRW-0022 rev1 随 T0 注册；astra 独立复审与真干跑待 T0 复审轮完成。",
    target_milestone="M7B", created_by="supervisor", at="2026-11-22T10:15:00+08:00",
))
print(digest)
