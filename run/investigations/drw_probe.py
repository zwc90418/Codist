import json
import re
import sys

FENCE = "```" + "codist-drawing\n"


def load(drw):
    raw = open(f"drawings/{drw}.md", encoding="utf-8").read()
    i = raw.index(FENCE) + len(FENCE)
    j = raw.index("\n```", i)
    return json.loads(raw[i:j])


for drw in sys.argv[1:]:
    b = load(drw)
    print("==", drw, "rev", b.get("revision"))
    print("  keys:", sorted(b))
    sc = b.get("scope") or {}
    print("  scope:", json.dumps(sc, ensure_ascii=False)[:500])
    for t in b.get("tasks", []):
        print("  task", t.get("task_id"), t.get("kind"), "| writes:", [w.get("path") for w in (t.get("writes") or [])])
    print("  ceilings:", json.dumps(b.get("ceilings"), ensure_ascii=False)[:200])
    print("  confirmation:", json.dumps(b.get("confirmation"), ensure_ascii=False)[:200])
