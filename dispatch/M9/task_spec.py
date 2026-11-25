"""打印图纸里某个任务的完整规格（steps/deliverables/expected/must_not/traces/touches）。"""

import json
import re
import sys

sys.path.insert(0, "src")

path, task_id = sys.argv[1], sys.argv[2]
text = open(path, encoding="utf-8").read()
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
for task in block["tasks"]:
    if task["task_id"] != task_id:
        continue
    print(json.dumps(task, ensure_ascii=False, indent=2))
    break
else:
    raise SystemExit(f"task {task_id} not found: {[t['task_id'] for t in block['tasks']]}")
