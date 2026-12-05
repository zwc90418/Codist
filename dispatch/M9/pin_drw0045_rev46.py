"""把 DRW-0045 草稿的 PRD pin 从 rev45 换到 rev46，并重算图纸占位。"""

import json
from datetime import datetime
from pathlib import Path

from codist import drawing_schema, review_placeholder

PATH = Path("dispatch/M9/DRAW-0045/DRW-0045.draft.md")
FENCE = "```codist-drawing\n"
PRD_HASH = "99f3b41156e3904d496f90f7698420e63baff7dbf6eff6f9a30b87b832c61e35"

text = PATH.read_text(encoding="utf-8")
start = text.index(FENCE) + len(FENCE)
end = text.index("\n```", start)
prose, block = text[:start], json.loads(text[start:end])

block["prd"] = {"id": "PRD-0001", "rev": 46, "hash": PRD_HASH}
block["tasks"][0]["traces"]["prd"] = {"id": "PRD-0001", "rev": 46, "hash": PRD_HASH}
PATH.write_text(prose + json.dumps(block, ensure_ascii=False, indent=2) + text[end:],
                encoding="utf-8", newline="\n")

digest = drawing_schema.drawing_hash({k: v for k, v in block.items() if k != "confirmation"})
out = Path("reviews/DRW-0045.rev1.placeholder.json")
placeholder = review_placeholder.make_placeholder(
    "drawing", "DRW-0045", 1, digest,
    reason="M9 收口修复（REQ-182/AC-208）：评审桥图纸 rev1 的独立评审待跑（先注册以派工，收口前补 @2 记录）",
    target_milestone="M9",
    created_by="supervisor",
    at=datetime.now().astimezone().isoformat(timespec="seconds"),
)
out.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("drawing hash", digest, "placeholder rewritten")
