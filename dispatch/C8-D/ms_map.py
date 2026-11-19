import json
from pathlib import Path
t = Path(r"F:\codist\docs\MILESTONES.draft.md").read_text(encoding="utf-8")
f = "```codist-milestones"
i = t.index(f); j = t.index("```", i + 10)
b = json.loads(t[i + len(f):j])
want = {"REQ-28", "REQ-60", "REQ-67", "REQ-70", "REQ-75", "REQ-81", "REQ-77"}
hits = {m["id"] for m in b["milestones"] if want & set(m.get("req_refs", []))}
print("milestones owning candidate REQs:", sorted(hits))
