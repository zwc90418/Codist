"""rev10 候选块：把 src/codist/ledger_view.py 加进 T07 的 modified（修复空骨架误判）。

只动机器块的两处：T07.declarations.modified 追加一条、revision 9→10。
散文由 wrap_drw0023.py 原样重包。
"""

import json
import pathlib

path = pathlib.Path("dispatch/M8/M8A/drawing-block.json")
block = json.loads(path.read_text(encoding="utf-8"))
task = next(t for t in block["tasks"] if t["task_id"] == "T07")
entries = task["declarations"]["modified"]
if not any(entry.get("path") == "src/codist/ledger_view.py" for entry in entries):
    entries.append({
        "path": "src/codist/ledger_view.py",
        "fields": [],
        "reason": (
            "T07 修复 P1：codist init 的空 ledger/ 骨架在 build_tier 被当损坏拒绝，"
            "与 next 的 empty_skeleton 口径不一致；只把合法空骨架视为零事件（AC-190 投影面的冷启动）"
        ),
    })
block["revision"] = 10
path.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("modified entries:", [entry["path"] for entry in entries])
print("revision:", block["revision"])
