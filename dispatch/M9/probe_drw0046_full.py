import json
import pathlib

text = pathlib.Path("drawings/DRW-0046.md").read_text(encoding="utf-8")
fence = "```" + "codist-drawing"
start = text.index(fence) + len(fence)
end = text.index("```", start)
block = json.loads(text[start:end])
print(json.dumps({k: v for k, v in block.items() if k != "tasks"}, ensure_ascii=False, indent=1)[:2500])
task = block["tasks"][0]
print("=== task meta ===")
print(json.dumps({k: task[k] for k in ("task_id", "kind", "title", "depends_on", "order_reason", "prerequisite", "touches", "traces")}, ensure_ascii=False, indent=1)[:2000])
print("=== expected ===")
print(json.dumps(task["expected"], ensure_ascii=False, indent=1)[:2500])
print("=== done_when / must_not ===")
print(json.dumps(task.get("done_when"), ensure_ascii=False, indent=1)[:1200])
print(json.dumps(task.get("must_not"), ensure_ascii=False, indent=1)[:1200])
print("=== declarations ===")
print(json.dumps(task.get("declarations"), ensure_ascii=False, indent=1)[:1500])
print("=== steps run ids ===")
for step in task["steps"]:
    print(step["n"], step.get("intent"), step.get("run"))
