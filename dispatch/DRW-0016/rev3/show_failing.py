"""Print the currently-failing steps (per closure gaps) with their commands."""
import json
import re

text = open(r"F:\codist\drawings\DRW-0016.md", encoding="utf-8").read()
m = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
data = json.loads(m.group(1))
want = {
    "T02": ["C-03"],
    "T04": ["C-03", "C-04"],
    "T05": ["C-02"],
    "T06": ["C-02"],
    "T07": ["C-02", "C-03"],
    "T08": ["C-02", "C-03"],
    "T09": ["C-02"],
    "T10": ["C-02", "C-03"],
    "T11": ["C-02", "C-03", "C-04"],
    "T12": ["C-02", "C-03", "C-04", "C-05", "C-06", "C-07"],
}
for task in data["tasks"]:
    tid = task["task_id"]
    if tid not in want:
        continue
    for s in task["steps"]:
        run = s.get("run") or {}
        if run.get("id") in want[tid]:
            print(f"{tid}/{run.get('id')}: {str(run.get('cmd'))[:160]}")
