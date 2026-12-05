"""List task steps and run commands from a rev2 drawing block (read-only)."""
from __future__ import annotations

import json
import pathlib
import re
import sys

for name in ("DRW-0020", "DRW-0021"):
    text = pathlib.Path("drawings", f"{name}.md").read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    assert match is not None
    block = json.loads(match.group(1))
    print(f"=== {name} rev{block['revision']} tasks={len(block['tasks'])} ===")
    total = 0
    for task in block["tasks"]:
        steps = task.get("steps") or []
        total += len(steps)
        print(f"-- {task['task_id']} {task.get('kind')} steps={len(steps)}")
        for step in steps:
            run = step.get("run") or {}
            print(f"  n={step.get('n')} intent={step.get('intent')} run={run.get('cmd')} expect={run.get('expect_exit')}")
            if step.get("negative"):
                neg = step["negative"]
                print(f"     negative={neg.get('cmd')} expect={neg.get('expect_exit')} code={neg.get('error_code')}")
    print("total steps", total)
