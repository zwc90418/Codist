"""Dump review-related REQs with their milestone and ACs."""
import json

ROOT = r"F:\codist"
prd = json.load(open(ROOT + r"\prd\PRD-0001.rev30.json", encoding="utf-8"))["machine"]
plan = json.load(open(ROOT + r"\docs\plan.milestones.json", encoding="utf-8"))
ms_of = plan["requirement_milestone"]
acs = {a["ac_id"]: a for a in prd["acceptance"]}

rows = []
for r in prd["requirements"]:
    rid = r.get("req_id") or r.get("id")
    text = r.get("text") or r.get("statement") or ""
    m = ms_of.get(rid)
    acs_of = r.get("acceptance") or []
    rows.append((rid, m, acs_of, text))

print("total reqs:", len(rows))
for rid, m, acs_of, text in sorted(rows, key=lambda x: int(str(x[0]).split("-")[1])):
    kinds = ",".join(sorted({acs[a]["verify"].get("kind", "?") for a in acs_of if a in acs}))
    print(f"{rid}\t{m}\t{acs_of}\t{kinds}\t{text[:110]}".replace("\n", " "))
