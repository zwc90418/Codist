"""DRW-0024 rev2：按 T01 的 propose(repair) 授权迁移三个既有测试夹具。"""

import json
import pathlib
from datetime import datetime, timedelta, timezone

from codist.declarations import drawing_hash

path = pathlib.Path("dispatch/M8/M8B/drawing-block.json")
block = json.loads(path.read_text(encoding="utf-8"))
task = next(t for t in block["tasks"] if t["task_id"] == "T01")
wanted = [
    ("tests/test_worker_contract.py", "T01 迁移裸文件评审夹具到 code-bundle（REQ-159 清单为唯一受审对象）"),
    ("tests/test_agents_config.py", "T01 迁移裸文件评审夹具到 code-bundle（同上）"),
    ("tests/test_review_channel.py", "T01 迁移裸文件评审夹具到 code-bundle（同上）"),
]
existing = {m["path"] for m in task["declarations"]["modified"]}
for rel, reason in wanted:
    if rel not in existing:
        task["declarations"]["modified"].append({"path": rel, "fields": [], "reason": reason})

block["revision"] = 2
block["confirmation"]["drawing_hash"] = drawing_hash(block)
block["confirmation"]["at"] = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
path.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("rev", block["revision"], "hash", block["confirmation"]["drawing_hash"])
print("T01 modified:", [m["path"] for m in block["tasks"][0]["declarations"]["modified"]])
