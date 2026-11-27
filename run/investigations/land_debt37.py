"""Land the DRW-0037 rev1 REVIEW-DEBT row (supervisor bookkeeping)."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

DIGEST = "af7e926098b2b9aba070e89f63012e43fcfb43343675319732cd6cfc150ba7aa"
root = Path("F:/codist")
path = root / "reviews" / "REVIEW-DEBT.json"
data = json.loads(path.read_text(encoding="utf-8"))
row = {
    "artifact": {"hash": DIGEST, "id": "DRW-0037", "kind": "drawing", "rev": 1},
    "due": "2026-12-31",
    "owner": "supervisor",
    "reason": "独立 fix-only 图 rev1：跨图依赖在运行时被一律判未满足（next_model._dep_done 只认本图任务号），"
              "导致 4 任务图从 T02 起无法自动推进；本图补跨图 accepted/skipped/deferred 判定与只读事实。"
              "占位文件在 reviews/DRW-0037.rev1.placeholder.json。",
    "status": "placeholder",
    "target_milestone": "M9",
}
items = data["items"]
if any(entry["artifact"]["id"] == "DRW-0037" and entry["artifact"]["rev"] == 1 for entry in items):
    print("row already present")
else:
    items.append(row)
    print("appended row; total", len(items))
data["updated_at"] = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("written", path.stat().st_size, "bytes")
