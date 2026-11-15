"""只读：打印 6 张图的机器块摘要（revision / scope / per-task traces / tasks / modules / pins）。"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from codist.drawing_parse import parse_document  # noqa: E402

IDS = ["DRW-0013", "DRW-0014", "DRW-0015", "DRW-0016", "DRW-0018", "DRW-0019"]

out = {}
for did in IDS:
    path = Path("drawings") / f"{did}.md"
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    block, findings = parse_document(text)
    assert block is not None, findings
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "```codist-drawing")
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == "```")
    tasks = block.get("tasks", [])
    req_union: list[str] = []
    ac_union: list[str] = []
    per_task = []
    for t in tasks:
        tr = t.get("traces") or {}
        for r in tr.get("req_refs") or []:
            if r not in req_union:
                req_union.append(r)
        for a in tr.get("ac_refs") or []:
            if a not in ac_union:
                ac_union.append(a)
        per_task.append(
            {
                "task_id": t.get("task_id"),
                "title": t.get("title"),
                "depends_on": t.get("depends_on"),
                "req_refs": tr.get("req_refs"),
                "ac_refs": tr.get("ac_refs"),
                "evidence": (t.get("done_when") or {}).get("evidence"),
            }
        )
    arch = block.get("architecture") or {}
    out[did] = {
        "path": str(path).replace("\\", "/"),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "bytes_len": len(raw),
        "title": block.get("title"),
        "schema": block.get("schema"),
        "revision": block.get("revision"),
        "milestone": block.get("milestone"),
        "prd_pin": block.get("prd"),
        "arch_pin": arch.get("arch"),
        "scope": block.get("scope"),
        "trace_req_union": req_union,
        "trace_ac_union": ac_union,
        "task_ids": [t.get("task_id") for t in tasks],
        "task_count": len(tasks),
        "per_task": per_task,
        "modules": [
            {"id": m.get("id"), "layer": m.get("layer"), "path_prefix": m.get("path_prefix")}
            for m in arch.get("modules", [])
        ],
        "module_count": len(arch.get("modules", [])),
        "entrypoint_count": len(arch.get("entrypoints", [])),
        "wiring_count": len(arch.get("wiring", [])),
        "block_lines": [start + 1, end + 1],
        "total_lines": len(lines),
        "confirmation": block.get("confirmation"),
        "handover": block.get("handover"),
    }

print(json.dumps(out, ensure_ascii=False, indent=2))
