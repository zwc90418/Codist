import json
import sys
from pathlib import Path

from codist import review_placeholder
from codist.declarations import drawing_hash
from codist.drawing_parse import parse_document

PRD = {
    "id": "PRD-0001",
    "rev": 35,
    "hash": "5cdc9d6220954c74ac6ff9d6c5a1344442411afb22a949c1d60ab5e51ab804a2",
}
ARCH = {
    "arch_id": "ARCH-0001",
    "revision": 26,
    "hash": "63306bb512c99b58ebdeceec16cc4b734134182cf26d60c51c637e3267244893",
}
AT = "2026-11-22T09:25:00+08:00"
CAP = "operator@2026-11-22T09:00+08:00:M7B-T0-A"
TARGET = {
    "DRW-0008": [
        ("arch_clock", "T01"),
        ("arch_evidence", "T02"),
        ("arch_register", "T01"),
    ],
    "DRW-0016": [("review_checks", "T02")],
}


def replace_fence(text: str, block: dict, fence: str) -> str:
    lines = text.splitlines(keepends=True)
    opening = next(i for i, line in enumerate(lines) if line.strip() == fence)
    closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
    body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
    return "".join(lines[: opening + 1]) + body + "".join(lines[closing:])


for drawing_id, entries in TARGET.items():
    path = Path(f"drawings/{drawing_id}.md")
    text = path.read_text(encoding="utf-8")
    block, findings = parse_document(text)
    assert block is not None and not findings, findings
    block["revision"] = 6
    block["prd"] = dict(PRD)
    block["architecture"]["arch"] = dict(ARCH)
    raw = block.get("handover")
    handovers = raw if isinstance(raw, list) else []
    existing = {(h.get("module"), h.get("to_drawing"), h.get("to_task")) for h in handovers if isinstance(h, dict)}
    for module, task in entries:
        key = (module, "DRW-0022", task)
        if key not in existing:
            handovers.append({
                "module": module,
                "to_drawing": "DRW-0022",
                "to_task": task,
                "capability_ref": CAP + "#handover",
            })
    block["handover"] = handovers
    digest = drawing_hash(block)
    block["confirmation"] = {
        "by": "supervisor",
        "at": AT,
        "capability_ref": CAP,
        "drawing_hash": digest,
    }
    path.write_text(replace_fence(text, block, "```codist-drawing"), encoding="utf-8", newline="\n")
    review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
        "drawing", drawing_id, 6, digest,
        reason=f"M7B T0：{drawing_id} rev6 只做跨图属主移交与上游 pin 重钉；独立评审待 T0 复审轮。",
        target_milestone="M7B", created_by="supervisor", at=AT,
    ))
    print(drawing_id, digest)
