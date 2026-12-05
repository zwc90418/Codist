"""Land the DRW-0035 rev1 REVIEW-DEBT row (supervisor bookkeeping) and refresh updated_at."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

root = Path("F:/codist")
path = root / "reviews" / "REVIEW-DEBT.json"
data = json.loads(path.read_text(encoding="utf-8"))
row = {
    "artifact": {"hash": "002ded63d2e0b051b0eee3638fbe818e90f2d3bc91e2e37c61149a19196692f8",
                 "id": "DRW-0035", "kind": "drawing", "rev": 1},
    "due": "2026-12-31",
    "owner": "supervisor",
    "reason": "独立 repair 图 rev1：债表单读快速路径（修 DRW-0033 无条件双采样打破的整图预览单读契约），"
              "写集仅 review_debt.py 与新用例文件。占位文件在 reviews/DRW-0035.rev1.placeholder.json。",
    "status": "placeholder",
    "target_milestone": "M9",
}
items = data["items"]
if any(entry["artifact"]["id"] == "DRW-0035" and entry["artifact"]["rev"] == 1 for entry in items):
    print("row already present")
else:
    items.append(row)
    print("appended row; total", len(items))
data["updated_at"] = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("written", path.stat().st_size, "bytes; updated_at", data["updated_at"])
