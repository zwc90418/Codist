import json
import pathlib
import re

md = pathlib.Path("drawings/DRW-0024.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", md, re.S).group(1))
js = json.loads(pathlib.Path("dispatch/M8/M8B/drawing-block.json").read_text(encoding="utf-8"))
print("md==json:", block == js, "rev:", block["revision"], "hash:", block["confirmation"]["drawing_hash"][:12])
tasks = block["tasks"]
print("tasks:", [t["task_id"] for t in tasks])
print("steps:", sum(len(t.get("steps") or []) for t in tasks), "expected:", sum(len(t.get("expected") or []) for t in tasks))
print("modules:", [m["id"] for m in block["architecture"]["modules"]])
