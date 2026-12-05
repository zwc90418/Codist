import json
import sys
from pathlib import Path

FENCE = "```" + "codist-drawing\n"
path = Path(sys.argv[1] if len(sys.argv) > 1 else "run/investigations/staging/DRAW-0037/DRW-0037.draft.md")
text = path.read_text(encoding="utf-8")
i = text.index(FENCE) + len(FENCE)
j = text.index("\n```", i)
b = json.loads(text[i:j])
for t in b["tasks"]:
    print("task", t["task_id"], t["kind"], "| deps", t.get("depends_on"))
    print("  deliverables", [(d.get("id"), d.get("name")) for d in t.get("deliverables", [])])
    print("  must_not", json.dumps(t.get("must_not"), ensure_ascii=False)[:400])
    for s in t.get("steps", []):
        r = s.get("run") or {}
        print(f"  {r.get('id')} intent={s.get('intent')} expect_exit={r.get('expect_exit')} cmd={r.get('cmd')}")
        print("     do:", s.get("do", "")[:160])
        print("     expect:", s.get("expect", "")[:200])
    print("  expected", json.dumps(t.get("expected"), ensure_ascii=False)[:600])
