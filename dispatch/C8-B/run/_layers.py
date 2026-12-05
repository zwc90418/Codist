import json
from pathlib import Path
t = Path(r"F:\codist\arch\ARCH-0001.md").read_text(encoding="utf-8")
f = "```codist-arch"
i = t.index(f); j = t.index("```", i + 10)
b = json.loads(t[i + len(f):j])
m = {x["id"]: x["layer"] for x in b["modules"]}
for k in ["drawing_parse", "drawing_registry", "drawing_schema", "canonical", "plan_model", "checklist", "closure", "drawing", "drawing_audit", "plan", "drawing_prd", "portability", "impact", "ledger_store"]:
    print(f"{k:<20} {m.get(k)}")
