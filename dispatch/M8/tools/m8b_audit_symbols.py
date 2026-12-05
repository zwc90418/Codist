import json
import pathlib

block = json.loads(pathlib.Path("dispatch/M8/M8B/drawing-block.json").read_text(encoding="utf-8"))
produced = set()
for task in block["tasks"]:
    for ref in task["declarations"].get("authority_of") or []:
        produced.add(ref)
    for d in task.get("deliverables") or []:
        for item in d.get("produces") or []:
            produced.add(item.get("ref"))
print("produced/authority:", sorted(produced))
for task in block["tasks"]:
    for d in task.get("deliverables") or []:
        for item in d.get("consumes") or []:
            ref = item.get("ref")
            if ref not in produced:
                print("UNPRODUCED consumes:", task["task_id"], d.get("name"), ref)
for edge in block["architecture"]["wiring"]:
    ref = edge.get("to", "").split("#", 1)[-1]
    if edge.get("to") and "#" in edge["to"] and edge["to"] not in produced:
        print("DANGLING wiring:", edge["id"], edge["to"])
