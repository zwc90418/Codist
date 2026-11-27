"""Ad-hoc: dump DRW-0028 machine block task declarations (runtime helper, not repo source)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import drawing_parse  # noqa: E402

raw = Path(r"F:\codist\drawings\DRW-0028.md").read_bytes()
blk, err = drawing_parse.parse_document(raw.decode("utf-8"))
print("err:", err)
print("rev:", blk.get("revision"), "forbidden:", blk.get("forbidden"))
for task in blk.get("tasks", []):
    d = task.get("declarations", {}) or {}
    print("-", task["task_id"], task.get("kind"), "|", task.get("title", "")[:36])
    print("   modified:", d.get("modified"))
    print("   created :", d.get("created"))
