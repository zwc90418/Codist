"""Land the DRW-0036 rev1 REVIEW-DEBT row (supervisor bookkeeping) and refresh updated_at."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

root = Path("F:/codist")
path = root / "reviews" / "REVIEW-DEBT.json"
data = json.loads(path.read_text(encoding="utf-8"))
row = {
    "artifact": {"hash": "058569dbd1df9dabc6b7ec223fc75499f4b959bf827a40d8e7d531fbd3c755d8",
                 "id": "DRW-0036", "kind": "drawing", "rev": 1},
    "due": "2026-12-31",
    "owner": "supervisor",
    "reason": "独立 repair 图 rev1：delta 复审契约可执行（提示词写清七字段逐字保留、拒收点名失配字段），"
              "修 DRW-0031 修轮无法在派发内收敛。占位文件在 reviews/DRW-0036.rev1.placeholder.json。",
    "status": "placeholder",
    "target_milestone": "M9",
}
items = data["items"]
if any(entry["artifact"]["id"] == "DRW-0036" and entry["artifact"]["rev"] == 1 for entry in items):
    print("row already present")
else:
    items.append(row)
    print("appended row; total", len(items))
data["updated_at"] = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("written", path.stat().st_size, "bytes")
