import json
import sys
from pathlib import Path

path = Path(sys.argv[1] if len(sys.argv) > 1 else "dispatch/M9/DRAW-0045/DRW-0045.draft.md")
text = path.read_text(encoding="utf-8")
fence = "```codist-drawing\n"
start = text.index(fence) + len(fence)
end = text.index("\n```", start)
block = json.loads(text[start:end])
for expr in sys.argv[2:]:
    value = block
    for part in expr.split("."):
        value = value[int(part)] if part.isdigit() else value[part]
    print(f"--- {expr} ---")
    print(json.dumps(value, ensure_ascii=False, indent=1)[:3000])
