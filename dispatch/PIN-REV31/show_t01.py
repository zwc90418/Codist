"""Dump T01/T02 structure from DRW-0016 rev3."""
import json
import re

text = open(r"F:\codist\drawings\DRW-0016.md", encoding="utf-8").read()
m = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
data = json.loads(m.group(1))
print("scope:", json.dumps(data["scope"], ensure_ascii=False)[:600])
for task in data["tasks"]:
    if task["task_id"] in ("T01", "T02"):
        print("\n==", task["task_id"], json.dumps(task["traces"], ensure_ascii=False))
        print(" deliverables:", json.dumps(task.get("deliverables"), ensure_ascii=False)[:800])
        print(" expected:", json.dumps(task.get("expected"), ensure_ascii=False)[:400])
        print(" done_when:", json.dumps(task.get("done_when"), ensure_ascii=False)[:300])
        for s in task["steps"]:
            run = s.get("run") or {}
            print("  ", run.get("id"), "|", s.get("intent"), "|", str(run.get("cmd"))[:110], "| exit", run.get("expect_exit"))
