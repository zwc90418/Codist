import json
from pathlib import Path

from codist import review_placeholder
from codist.declarations import drawing_hash
from codist.drawing_parse import parse_document

ARCH_HASH = "63306bb512c99b58ebdeceec16cc4b734134182cf26d60c51c637e3267244893"
AT = "2026-11-22T09:20:00+08:00"
CAP = "operator@2026-11-22T09:00+08:00:M7B-T0-A"


def replace_fence(text: str, block: dict, fence: str) -> str:
    lines = text.splitlines(keepends=True)
    opening = next(i for i, line in enumerate(lines) if line.strip() == fence)
    closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
    body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
    return "".join(lines[: opening + 1]) + body + "".join(lines[closing:])


p = Path("drawings/DRW-0022.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_document(text)
assert block is not None and not findings, findings
block["architecture"]["arch"]["hash"] = ARCH_HASH
digest = drawing_hash(block)
block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": CAP,
    "drawing_hash": digest,
}
p.write_text(replace_fence(text, block, "```codist-drawing"), encoding="utf-8", newline="\n")
review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
    "drawing", "DRW-0022", 1, digest,
    reason="DRW-0022 rev1 随 T0 注册；astra 独立复审与真干跑在 T0 复审轮完成前登记为评审债。",
    target_milestone="M7B", created_by="supervisor", at=AT,
))
print("drawing", digest)

arch_placeholder = review_placeholder.make_placeholder(
    "arch", "ARCH-0001", 26, ARCH_HASH,
    reason="T0 ARCH rev26 先随 T0 注册，astra 独立复审待 T0 复审轮完成。",
    target_milestone="M7B", created_by="supervisor", at=AT,
)
review_placeholder.write_placeholder(".", arch_placeholder)
print("arch placeholder updated")
