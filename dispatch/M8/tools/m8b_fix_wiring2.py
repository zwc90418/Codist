"""修正 T04 符号与 W-06：produces/review_report#main、error_code 用既有码。"""

import json
import pathlib

from codist.declarations import drawing_hash

path = pathlib.Path("dispatch/M8/M8B/drawing-block.json")
block = json.loads(path.read_text(encoding="utf-8"))
arch = block["architecture"]

w = next(x for x in arch["wiring"] if x["id"] == "W-06")
w["to"] = "review_report#main"
w["negative"]["error_code"] = "E_REVIEW_RECORD_STALE"
w["negative_case"] = "reviews/RV-0007 的受审字节被改动后 check 判 stale（E_REVIEW_RECORD_STALE），不返 0"

task = next(t for t in block["tasks"] if t["task_id"] == "T04")
module = next(d for d in task["deliverables"] if d.get("name") == "src/codist/review_report.py")
module["produces"] = [{"kind": "symbol", "ref": "review_report#main"}]

block["confirmation"]["drawing_hash"] = drawing_hash(block)
path.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("ok", block["confirmation"]["drawing_hash"])
