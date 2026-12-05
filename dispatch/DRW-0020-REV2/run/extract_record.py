"""Extract review-record inputs from a rev2 drawing block (read-only)."""
from __future__ import annotations

import json
import pathlib
import re

for name in ("DRW-0020", "DRW-0021"):
    text = pathlib.Path("drawings", f"{name}.md").read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    assert match is not None
    block = json.loads(match.group(1))
    print(f"=== {name} ===")
    print("scope", json.dumps(block.get("scope"), ensure_ascii=False, indent=2))
    print("labels", [t.get("task_id") for t in block["tasks"]])
    print("traces", json.dumps(
        [{k: t.get("traces", {}).get(k) for k in ("req_refs", "ac_refs")} for t in block["tasks"]],
        ensure_ascii=False,
    ))
    print("deliverable reqs", sorted({
        ref for task in block["tasks"] for d in task.get("deliverables", [])
        for ref in d.get("req_refs", [])
    }))
    print("materials candidates")
    for path in (
        f"drawings/{name}.md",
        f"reviews/{name}.rev1.review.json",
        f"dispatch/{name}/review-task-r1.md",
        f"dispatch/{name}/codex-r1.md",
        f"dispatch/DRW-0020-REV2/run/{name}.rev1.md.bak",
    ):
        print(" ", path)
