"""修正 EP-06 的 e2e 与 W-06 的 error_code；把 review_report#check 补进 T04 交付物 produces。"""

import json
import pathlib

from codist.declarations import drawing_hash

path = pathlib.Path("dispatch/M8/M8B/drawing-block.json")
block = json.loads(path.read_text(encoding="utf-8"))
arch = block["architecture"]

ep = next(e for e in arch["entrypoints"] if e["id"] == "EP-06")
ep["e2e"] = {"cmd": "{python} -m codist.review check reviews/RV-0007 --blast", "expect_exit": 0}

w = next(x for x in arch["wiring"] if x["id"] == "W-06")
w["negative"]["error_code"] = "E_REVIEW_BLAST_UNREPORTED"

# T04 的模块交付物要声明 check 符号
task = next(t for t in block["tasks"] if t["task_id"] == "T04")
module = next(d for d in task["deliverables"] if d.get("name") == "src/codist/review_report.py")
refs = {item.get("ref") for item in module.get("produces") or []}
if "review_report#check" not in refs:
    module.setdefault("produces", []).append({"kind": "symbol", "ref": "review_report#check"})

block["confirmation"]["drawing_hash"] = drawing_hash(block)
path.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("EP-06:", json.dumps(ep, ensure_ascii=False))
print("W-06:", json.dumps(w, ensure_ascii=False)[:300])
print("T04 produces:", [item.get("ref") for item in module.get("produces") or []])
