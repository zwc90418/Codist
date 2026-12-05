import json
import pathlib

block = json.loads(pathlib.Path("drawings/DRW-0023.rev9.json").read_text(encoding="utf-8"))
for task in block["tasks"]:
    if task["task_id"] != "T07":
        continue
    print("title:", task.get("title"))
    print("kind:", task.get("kind"), "deps:", task.get("depends_on"))
    print("modules:", json.dumps(task.get("modules"), ensure_ascii=False))
    print("deliverables:", json.dumps(task.get("deliverables"), ensure_ascii=False)[:800])
    print("steps:", json.dumps(task.get("steps"), ensure_ascii=False)[:1200])
    print("expected:", json.dumps(task.get("expected"), ensure_ascii=False)[:1200])
