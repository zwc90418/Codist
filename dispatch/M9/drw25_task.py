"""Dump one task of DRW-0025 (default T01) as readable text (read-only)."""

import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
TASK = sys.argv[1] if len(sys.argv) > 1 else "T01"

text = io.open("drawings/DRW-0025.md", encoding="utf-8").read()
fence = "`" * 3 + "codist-drawing"
start = text.index(fence) + len(fence)
block = json.loads(text[start:text.index("`" * 3, start)])
task = next(t for t in block["tasks"] if t["task_id"] == TASK)
print(json.dumps(task, ensure_ascii=False, indent=2))
