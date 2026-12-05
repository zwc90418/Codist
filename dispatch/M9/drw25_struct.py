"""Dump DRW-0025 draft machine-block structure (read-only, compact)."""

import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
text = io.open("dispatch/M9/DRAW-M9A/DRW-0025.draft.md", encoding="utf-8").read()
fence = "`" * 3 + "codist-drawing"
start = text.index(fence) + len(fence)
end = text.index("`" * 3, start)
block = json.loads(text[start:end])

arch = block.get("architecture") or {}
print("architecture keys:", sorted(arch))
print("  arch pin:", json.dumps(arch.get("arch"), ensure_ascii=False))
print("  layers:", len(arch.get("layers") or []), "modules:", len(arch.get("modules") or []))
print("scope keys:", sorted(block.get("scope") or {}))
print("entry:", json.dumps(block.get("entry"), ensure_ascii=False)[:300])
print("forbidden:", json.dumps(block.get("forbidden"), ensure_ascii=False)[:300])
for idx, task in enumerate(block.get("tasks") or []):
    print(f"task[{idx}] keys:", sorted(task))
    print("   ", json.dumps({k: task[k] for k in list(sorted(task))[:6]}, ensure_ascii=False)[:400])
