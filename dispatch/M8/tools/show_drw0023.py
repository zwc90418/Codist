import json
import pathlib

reg = json.loads(pathlib.Path("drawings/REGISTRY.json").read_text(encoding="utf-8"))
for e in reg["entries"]:
    if e["drawing_id"] == "DRW-0023":
        print(e["revision"], e["at"], e["drawing_hash"][:12])

block = json.loads(pathlib.Path("drawings/DRW-0023.rev9.json").read_text(encoding="utf-8"))
print("keys:", sorted(block))
for t in block.get("tasks", []):
    print("-", t.get("task_id"), "|", t.get("title"), "| deps:", t.get("depends_on"))
