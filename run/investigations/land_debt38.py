"""Land the DRW-0038 rev1 REVIEW-DEBT row (supervisor bookkeeping)."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIGEST = "b3576564750b007d8b71dcd868f6afa5bd7211363ec0dccce94b5b5e287d962d"
root = Path("F:/codist")
path = root / "reviews" / "REVIEW-DEBT.json"
data = json.loads(path.read_text(encoding="utf-8"))
row = {
    "artifact": {"hash": DIGEST, "id": "DRW-0038", "kind": "drawing", "rev": 1},
    "due": "2026-12-31",
    "owner": "supervisor",
    "reason": "独立 repair 图 rev1：通道自检提示词与回执契约一致（探针只许要一份 JSON 回执），"
              "修评审通道 15/15 自检失败导致整条评审不可用。占位文件在 reviews/DRW-0038.rev1.placeholder.json。",
    "status": "placeholder",
    "target_milestone": "M9",
}
items = data["items"]
if any(entry["artifact"]["id"] == "DRW-0038" and entry["artifact"]["rev"] == 1 for entry in items):
    print("row already present")
else:
    items.append(row)
    print("appended row; total", len(items))
data["updated_at"] = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("written", path.stat().st_size, "bytes")
