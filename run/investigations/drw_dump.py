import json
import sys

FENCE = "```" + "codist-drawing\n"


def load(drw):
    raw = open(f"drawings/{drw}.md", encoding="utf-8").read()
    i = raw.index(FENCE) + len(FENCE)
    j = raw.index("\n```", i)
    return json.loads(raw[i:j])


b = load(sys.argv[1])
out = sys.argv[2] if len(sys.argv) > 2 else ""
if out:
    open(out, "w", encoding="utf-8", newline="\n").write(json.dumps(b, ensure_ascii=False, indent=1))
    print("saved", out, "bytes", len(json.dumps(b, ensure_ascii=False)))
print("prd", b["prd"])
print("arch", b["architecture"]["arch"])
print("modules", json.dumps(b["architecture"]["modules"], ensure_ascii=False)[:400])
print("entrypoints", json.dumps(b["architecture"]["entrypoints"], ensure_ascii=False)[:400])
print("handover", json.dumps(b["handover"], ensure_ascii=False)[:300])
t = b["tasks"][0]
print("task keys", sorted(t))
print("steps", len(t["steps"]), [s.get("run", {}).get("id") for s in t["steps"]])
