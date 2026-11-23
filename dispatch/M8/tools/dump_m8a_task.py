import json
import pathlib

block = json.loads(pathlib.Path("dispatch/M8/M8A/drawing-block.json").read_text(encoding="utf-8"))
print("arch:", json.dumps(block["architecture"]["arch"], ensure_ascii=False))
print("ceilings:", json.dumps(block["architecture"]["ceilings"], ensure_ascii=False))
print("forbidden_edges:", json.dumps(block["architecture"]["forbidden_edges"], ensure_ascii=False)[:300])
print("handover:", json.dumps(block.get("handover"), ensure_ascii=False)[:300])
print("prd:", json.dumps(block.get("prd"), ensure_ascii=False))
task = block["tasks"][0]
print("task keys:", sorted(task))
for key in ("task_id", "title", "kind", "prerequisite", "traces", "deliverables", "steps", "expected", "done_when", "must_not", "order_reason", "touches"):
    print("--", key, ":", json.dumps(task.get(key), ensure_ascii=False)[:900])
