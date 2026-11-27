import json
import re
import sys

fence = chr(96) * 3
text = open("prd/PRD-0001.md", encoding="utf-8").read()
block = json.loads(re.findall(fence + r"codist-prd\n(.*?)\n" + fence, text, re.S)[-1])
acs = {a["ac_id"]: a for a in block.get("acceptance", [])}
for rid in sys.argv[1:]:
    row = next((r for r in block["requirements"] if r["req_id"] == rid), None)
    if not row:
        print(rid, "MISSING")
        continue
    print("===", rid, row.get("statement", "")[:400])
    for ac_id in row.get("acceptance", []) or []:
        ac = acs.get(ac_id if isinstance(ac_id, str) else ac_id.get("ac_id"))
        if not ac:
            print("  ", ac_id, "AC-MISSING")
            continue
        cases = ac.get("cases")
        print("  ", ac["ac_id"], "CASES" if isinstance(cases, list) else "single", len(cases) if isinstance(cases, list) else "")
        print("     ", str(ac.get("criterion", ""))[:600].replace("\n", " "))
