"""统计 run5 产出的 @7 图纸里的 do/intent/expect、交付物索引与覆盖声明。"""

from __future__ import annotations

import collections
import json
import pathlib
import re

MD = pathlib.Path(r"E:\codist_run5\drawings\DRW-0001.md")
text = MD.read_text(encoding="utf-8", errors="replace")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
if match is None:
    raise SystemExit("no json fence")
block = json.loads(match.group(1))
tasks = block["tasks"]
steps = [step for task in tasks for step in task.get("steps", [])]
deliverables = [item for task in tasks for item in task.get("deliverables", [])]
print("schema", block["schema"])
print("tasks", len(tasks), "steps", len(steps))
print("with_do", sum("do" in step for step in steps), "with_expect", sum("expect" in step for step in steps))
print("intent", dict(collections.Counter(step.get("intent") for step in steps)))
print("deliverables", len(deliverables),
      "produces", sum("produces" in item for item in deliverables),
      "infrastructure", sum("infrastructure" in item for item in deliverables))
print("created_paths", sum(len(task.get("declarations", {}).get("created", [])) for task in tasks))
print("wiring", len(block["architecture"]["wiring"]),
      "entrypoints", len(block["architecture"]["entrypoints"]))
print("scope_req", len(block["scope"]["req_refs"]), "scope_ac", len(block["scope"]["ac_refs"]))
