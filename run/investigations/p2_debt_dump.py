import json
from pathlib import Path

doc = json.loads(Path("reviews/P2-DEBT.json").read_text(encoding="utf-8"))
items = doc.get("items") or []
print("total", len(items))
open_items = [i for i in items if i.get("status") not in ("closed", "waived", "adjudicated", "resolved")]
print("open", len(open_items))
for i in open_items:
    print("-", i.get("id"), "|", i.get("status"), "|", str(i.get("summary") or i.get("title") or i.get("note") or "")[:110])
