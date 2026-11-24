"""Show DRW-0025 draft machine-block header (read-only)."""

import io
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
text = io.open("dispatch/M9/DRAW-M9A/DRW-0025.draft.md", encoding="utf-8").read()
fence = "`" * 3 + "codist-drawing"
start = text.index(fence) + len(fence)
end = text.index("`" * 3, start)
block = json.loads(text[start:end])
for key in ("schema", "drawing_id", "revision", "title", "prd", "arch", "milestone", "confirmation"):
    if key in block:
        print(f"{key}: {json.dumps(block[key], ensure_ascii=False)[:300]}")
print("keys:", sorted(block))
print("tasks:", [t.get("id") for t in block.get("tasks") or []])
