"""Print short criteria for the 13 unclaimed ACs + their REQs."""
import json

prd = json.load(open(r"F:\codist\prd\PRD-0001.rev30.json", encoding="utf-8"))["machine"]
want = ["AC-22", "AC-26", "AC-27", "AC-28", "AC-40", "AC-41", "AC-42", "AC-43",
        "AC-46", "AC-47", "AC-48", "AC-73", "AC-141"]
by = {a["ac_id"]: a for a in prd["acceptance"]}
for w in want:
    a = by.get(w)
    if not a:
        print(f"{w}: MISSING")
        continue
    crit = a["criterion"].replace("\n", " ")
    kind = a["verify"].get("kind")
    print(f"{w} [{kind}] {crit[:160]}")
    if "cases" in a["verify"]:
        for c in a["verify"]["cases"]:
            print(f"    {c['id']}: {c['cmd'][:120]}")
