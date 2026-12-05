import json
import re

fence = chr(96) * 3
text = open("prd/PRD-0001.md", encoding="utf-8").read()
block = json.loads(re.findall(fence + r"codist-prd\n(.*?)\n" + fence, text, re.S)[-1])
acs = {a["ac_id"]: a for a in block.get("acceptance", [])}
plan = json.load(open("docs/plan.milestones.json", encoding="utf-8"))
print("plan keys", list(plan))
# 找 REQ → milestone 归属
owner = {}
for key, value in plan.items():
    if isinstance(value, dict):
        for rid in value.get("req_refs", []) or []:
            owner[rid] = key
print("owner sample", list(owner.items())[:5])
m9 = [r for r, m in owner.items() if m == "M9"]
print("M9 reqs", len(m9), sorted(m9))
for rid in sorted(m9):
    row = next((r for r in block["requirements"] if r["req_id"] == rid), None)
    if not row:
        continue
    for ac_id in row.get("acceptance", []) or []:
        ac = acs.get(ac_id if isinstance(ac_id, str) else ac_id.get("ac_id"))
        if not ac:
            print(rid, ac_id, "AC-MISSING")
            continue
        cases = ac.get("cases")
        n = len(cases) if isinstance(cases, list) else 0
        print(rid, ac_id, "cases" if n else "single", n, "|", str(ac.get("criterion", ""))[:90].replace("\n", " "))
