"""诊断 DRW-0026 rev2 注册时「干跑记录不是这一稿」的根因。"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "src")
from codist import drawing_schema  # noqa: E402

FENCE = "```codist-drawing"


def load(path):
    text = Path(path).read_text(encoding="utf-8")
    start = text.index(FENCE) + len(FENCE)
    end = text.index("```", start)
    return json.loads(text[start:end]), text


rev1, _ = load("drawings/archive/DRW-0026.rev1.md")
draft, draft_text = load("dispatch/M9/DRAW-M9B/DRW-0026.draft.md")
print("rev1 hash", drawing_schema.drawing_hash(rev1), "| keys", list(rev1)[:5])
print("draft hash", drawing_schema.drawing_hash(draft), "| confirmation in draft:", "confirmation" in draft)

# 模拟 register 的插入：若插入后 hash 变了，说明 drawing_hash 把 confirmation 也算进去
inserted = dict(draft)
inserted["confirmation"] = {"by": "supervisor", "at": "2026-11-26T06:00:00+08:00",
                            "capability_ref": "x", "drawing_hash": drawing_schema.drawing_hash(draft)}
print("hash after adding confirmation:", drawing_schema.drawing_hash(inserted))

dry = Path("dispatch/DRW-0026/dry-run.md").read_text(encoding="utf-8")
print("dry-run hash lines:", re.findall(r"^drawing_hash:[ \t]*(.*?)[ \t]*$", dry, re.M))
print("dry-run at lines:", re.findall(r"^at:[ \t]*(.*?)[ \t]*$", dry, re.M))
