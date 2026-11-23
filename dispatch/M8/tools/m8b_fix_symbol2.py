"""修 T05 consumes 与 W-04 指向 review_report#main。"""

import json
import pathlib

from codist.declarations import drawing_hash

path = pathlib.Path("dispatch/M8/M8B/drawing-block.json")
block = json.loads(path.read_text(encoding="utf-8"))

w = next(x for x in block["architecture"]["wiring"] if x["id"] == "W-04")
w["to"] = "review_report#main"

task = next(t for t in block["tasks"] if t["task_id"] == "T05")
for d in task.get("deliverables") or []:
    for item in d.get("consumes") or []:
        if item.get("ref") == "review_report#ReviewReport":
            item["ref"] = "review_report#main"

block["confirmation"]["drawing_hash"] = drawing_hash(block)
path.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("ok")
