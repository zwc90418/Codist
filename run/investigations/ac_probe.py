import json
import re
import sys
from pathlib import Path

raw = Path("prd/PRD-0001.md").read_text(encoding="utf-8")
blocks = re.findall(r"\{[^{}]*\}", raw)
want_ac = set(sys.argv[1:])
see = {}
for b in blocks:
    try:
        o = json.loads(b)
    except Exception:
        continue
    if isinstance(o, dict) and o.get("ac_id") in want_ac:
        see[o["ac_id"]] = o
for ac in sorted(see):
    o = see[ac]
    print("==", ac, "| req", o.get("req_id"))
    print("   criterion:", (o.get("criterion") or "")[:300])
    print("   verify:", json.dumps(o.get("verify"), ensure_ascii=False)[:900])
