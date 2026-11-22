import json
from pathlib import Path

from codist import review_placeholder
from codist.declarations import drawing_hash
from codist.drawing_parse import parse_document

PRD = {
    "id": "PRD-0001",
    "rev": 35,
    "hash": "5cdc9d6220954c74ac6ff9d6c5a1344442411afb22a949c1d60ab5e51ab804a2",
}
AT = "2026-11-22T09:30:00+08:00"
CAP = "operator@2026-11-22T09:00+08:00:M7B-T0-A"


def replace_fence(text: str, block: dict, fence: str) -> str:
    lines = text.splitlines(keepends=True)
    opening = next(i for i, line in enumerate(lines) if line.strip() == fence)
    closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
    body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
    return "".join(lines[: opening + 1]) + body + "".join(lines[closing:])


for drawing_id in ("DRW-0008", "DRW-0016"):
    path = Path(f"drawings/{drawing_id}.md")
    text = path.read_text(encoding="utf-8")
    block, findings = parse_document(text)
    assert block is not None and not findings, findings
    for task in block["tasks"]:
        traces = task.setdefault("traces", {})
        traces["prd"] = dict(PRD)
        prereq = task.get("prerequisite")
        if isinstance(prereq, list):
            task["prerequisite"] = [
                "prd_registered(PRD-0001,35)" if isinstance(item, str) and item.startswith("prd_registered(PRD-0001,") else item
                for item in prereq
            ]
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
        reason=f"M7B T0：{drawing_id} rev6 只做跨图属主移交、上游 pin 与 traces 重钉；独立评审待 T0 复审轮。",
        target_milestone="M7B", created_by="supervisor", at=AT,
    ))
    print(drawing_id, digest)
