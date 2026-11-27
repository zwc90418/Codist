import json
import sys
from pathlib import Path

FENCE = "```" + "codist-drawing\n"
path = Path(sys.argv[1])
want = set(sys.argv[2:])
text = path.read_text(encoding="utf-8")
i = text.index(FENCE) + len(FENCE)
j = text.index("\n```", i)
b = json.loads(text[i:j])
for tk in b["tasks"]:
    if want and tk["task_id"] not in want:
        continue
    print("==", tk["task_id"], tk["title"])
    print("  deliverables", [(d["id"], d["name"]) for d in tk["deliverables"]])
    print("  created", [c.get("path") for c in tk["declarations"].get("created", [])])
    print("  modified", [c.get("path") for c in tk["declarations"].get("modified", [])])
    print("  prerequisite", tk.get("prerequisite"))
    print("  must_not", json.dumps(tk.get("must_not"), ensure_ascii=False)[:300])
