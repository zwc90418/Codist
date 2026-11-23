import json
import pathlib

block = json.loads(pathlib.Path("drawings/DRW-0023.rev9.json").read_text(encoding="utf-8"))
task = next(t for t in block["tasks"] if t["task_id"] == "T07")
print(json.dumps(task.get("declarations"), ensure_ascii=False, indent=1))
print("keys:", sorted(task))
