import json
from pathlib import Path
p = Path(r"F:\codist\docs\plan.milestones.json")
b = json.loads(p.read_text(encoding="utf-8"))
b["prd"] = {"hash": "190d9c46f06af080d6db40a018170a1d0bf96065bca8decaa07881e67c62e075", "id": "PRD-0001", "rev": 34}
b["arch"] = {"hash": "1462f57565f80976a344d0c82b5567d46d18fa517d85b12184c946a32f42e50b", "id": "ARCH-0001", "rev": 21}
p.write_text(json.dumps(b, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("pins updated")
