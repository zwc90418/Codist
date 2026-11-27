import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

FENCE = "```" + "codist-drawing\n"
path = Path(sys.argv[1] if len(sys.argv) > 1 else "run/investigations/staging/DRAW-0037/DRW-0037.draft.md")
text = path.read_text(encoding="utf-8")
i = text.index(FENCE) + len(FENCE)
j = text.index("\n```", i)
b = json.loads(text[i:j])
print("drawing_id", b["drawing_id"], "rev", b["revision"], "milestone", b["milestone"])
print("prd", b["prd"])
print("arch", b["architecture"]["arch"])
print("confirmation", json.dumps(b.get("confirmation"), ensure_ascii=False))
print("scope", json.dumps(b["scope"], ensure_ascii=False))
print("tasks", [(x["task_id"], x["kind"]) for x in b["tasks"]])
for t in b["tasks"]:
    print("  step ids", [s.get("run", {}).get("id") for s in t.get("steps", [])])
    print("  modified", [m.get("path") for m in (t.get("declarations") or {}).get("modified", [])])
