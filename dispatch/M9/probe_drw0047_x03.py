import json
import pathlib

text = pathlib.Path("drawings/DRW-0047.md").read_text(encoding="utf-8")
fence = "```" + "codist-drawing"
i = text.index(fence) + len(fence)
j = text.index("```", i)
block = json.loads(text[i:j])
for task in block["tasks"]:
    if task["task_id"] != "T01":
        continue
    for entry in task["expected"]:
        if entry["id"] == "X-03":
            print("X-03:", entry["assert"])
    print("--- must_not ---")
    for item in task["must_not"]:
        print("-", item)
