import json
import pathlib

block = json.loads(pathlib.Path("dispatch/M8/M8A/drawing-block.json").read_text(encoding="utf-8"))
print("block revision:", block.get("revision"), "hash:", str(block.get("drawing_hash"))[:12])
task = next(t for t in block["tasks"] if t["task_id"] == "T07")
print("touches:", json.dumps(task.get("touches"), ensure_ascii=False, indent=1))
print("must_not:", json.dumps(task.get("must_not"), ensure_ascii=False)[:600])
