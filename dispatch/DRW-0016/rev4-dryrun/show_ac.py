"""Show AC-140 / AC-139 / AC-141 cases from PRD rev31."""
import json

prd = json.load(open(r"F:\codist\prd\PRD-0001.rev31.json", encoding="utf-8"))["machine"]
by = {a["ac_id"]: a for a in prd["acceptance"]}
for aid in ("AC-139", "AC-140", "AC-141"):
    a = by[aid]
    print("==", aid, a["verify"].get("kind"))
    print("  criterion:", a["criterion"][:300])
    for c in a["verify"].get("cases", []):
        print("   ", c["id"], c["cmd"], "exit", c.get("expect_exit"))
