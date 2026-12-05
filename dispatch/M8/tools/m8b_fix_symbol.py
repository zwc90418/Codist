"""把 T04 的 authority_of 与 produces 统一到 review_report#main（符号权威在 authority_of）。"""

import json
import pathlib

from codist.declarations import drawing_hash

path = pathlib.Path("dispatch/M8/M8B/drawing-block.json")
block = json.loads(path.read_text(encoding="utf-8"))
task = next(t for t in block["tasks"] if t["task_id"] == "T04")
task["declarations"]["authority_of"] = ["review_report#main"]
module = next(d for d in task["deliverables"] if d.get("name") == "src/codist/review_report.py")
module["produces"] = [{"kind": "symbol", "ref": "review_report#main"}]
block["confirmation"]["drawing_hash"] = drawing_hash(block)
path.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("authority_of:", task["declarations"]["authority_of"])
