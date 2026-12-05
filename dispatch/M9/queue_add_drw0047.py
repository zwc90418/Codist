"""把 DRW-0047 写进督导队列（无在跑的督导 → 没有租约凭据；按 tool-validated 形状写 queue.json）。"""

import json
import os
import pathlib
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

DRAWING = "DRW-0047"
root = pathlib.Path(".").resolve()
tz = ZoneInfo("Asia/Shanghai")
queue_path = root / "run/supervisor/queue.json"

reg = json.loads((root / "drawings/REGISTRY.json").read_text(encoding="utf-8"))["entries"]
pin = [e for e in reg if e["drawing_id"] == DRAWING][-1]
state = json.loads(queue_path.read_text(encoding="utf-8"))
print("before:", json.dumps(state, ensure_ascii=False))
if any(item.get("drawing_id") == DRAWING for item in state["pending"]):
    print("already queued")
    raise SystemExit(0)

now = datetime.now(tz).isoformat(timespec="seconds")
state["pending"] = [{
    "drawing_id": pin["drawing_id"],
    "revision": pin["revision"],
    "drawing_hash": pin["drawing_hash"],
    "enqueued_at": now,
    "by": "codist.supervisor",
}]
state["epoch"] = int(state["epoch"]) + 1
state["updated_at"] = now
fd, tmp = tempfile.mkstemp(dir=queue_path.parent, prefix=".queue-", suffix=".json")
with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
    fh.write(json.dumps(state, ensure_ascii=False, sort_keys=True) + "\n")
os.replace(tmp, queue_path)
print("after:", json.dumps(json.loads(queue_path.read_text(encoding="utf-8")), ensure_ascii=False))
