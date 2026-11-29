import json
import pathlib

text = pathlib.Path("drawings/DRW-0046.md").read_text(encoding="utf-8")
fence = "```" + "codist-drawing"
start = text.index(fence) + len(fence)
end = text.index("```", start)
block = json.loads(text[start:end])
task = block["tasks"][0]
print("task keys:", sorted(task))
for d in task["deliverables"]:
    print(json.dumps(d, ensure_ascii=False)[:230])
print("--- done_when ---")
print(json.dumps(task.get("done_when"), ensure_ascii=False)[:800])
print("--- steps ---", len(task.get("steps", [])))
print(json.dumps(task["steps"][0], ensure_ascii=False)[:300])
