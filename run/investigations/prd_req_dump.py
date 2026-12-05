import json
import re
import sys

want = sys.argv[1:]
text = open("prd/PRD-0001.md", encoding="utf-8").read()
fence = chr(96) * 3
blocks = re.findall(fence + r"codist-prd\n(.*?)\n" + fence, text, re.S)
print("blocks", len(blocks))
data = json.loads(blocks[-1])
print("prd rev", data.get("revision"), "reqs", len(data.get("requirements", [])))
reqs = {r["req_id"]: r for r in data.get("requirements", [])}
acs = {a["ac_id"]: a for a in data.get("acceptance", [])}
for rid in want:
    r = reqs.get(rid)
    if not r:
        print(rid, "MISSING")
        continue
    print("===", rid)
    print("statement:", r.get("statement"))
    print("acceptance:", r.get("acceptance"))
    for ac in r.get("acceptance", []) or []:
        a = acs.get(ac if isinstance(ac, str) else ac.get("ac_id"))
        if a:
            print("  ", a["ac_id"], json.dumps(a.get("criterion", ""), ensure_ascii=False)[:300])
            print("     cases:", [c.get("case_id") for c in a.get("cases", [])] if isinstance(a.get("cases"), list) else a.get("cases"))
        else:
            print("  ", ac, "AC-MISSING")
