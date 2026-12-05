"""给已注册图纸追加占位债（幂等）。用法：py ... <drawing-id> <rev> <hash> <reason>"""

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(".")
DEBT = ROOT / "reviews" / "REVIEW-DEBT.json"
drawing_id, rev, digest, reason = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
row = {
    "artifact": {"hash": digest, "id": drawing_id, "kind": "drawing", "rev": rev},
    "due": "2026-12-31",
    "owner": "supervisor",
    "reason": reason,
    "status": "placeholder",
    "target_milestone": "M9",
}
table = json.loads(DEBT.read_text(encoding="utf-8"))
items = table["items"]
key = ("drawing", drawing_id, rev)
have = {(i["artifact"].get("kind"), i["artifact"].get("id"), i["artifact"].get("rev")) for i in items}
if key in have:
    print("already present")
else:
    items.append(row)
    table["updated_at"] = datetime.now().astimezone().isoformat(timespec="seconds")
    DEBT.write_text(json.dumps(table, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("debt items", len(items))

sys.path.insert(0, "src")
from codist import review_debt  # noqa: E402

print("checks:", review_debt.check(ROOT))
print("outstanding:", [(r["artifact"]["id"], r["artifact"]["rev"]) for r in review_debt.outstanding(ROOT)])
