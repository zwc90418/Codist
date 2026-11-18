"""图纸骨架：从 PRD 与里程碑派生任务/依赖/交付物草稿（REQ-67）。"""

from __future__ import annotations

import re
from typing import Any


def _deliverable_path(verify: Any) -> str | None:
    if not isinstance(verify, dict) or verify.get("kind") != "command":
        return None
    command = verify.get("cmd")
    if not isinstance(command, str):
        return None
    tokens = command.split()
    if len(tokens) != 4 or tokens[0] not in {"python", "{python}"}:
        return None
    if tokens[1:3] != ["-m", "unittest"]:
        return None
    module = tokens[3]
    if module in {"discover", "tests"} or not re.fullmatch(r"[a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)*", module, re.ASCII):
        return None
    parts = module.split(".")
    if parts[0] == "tests":
        return f"tests/{parts[1]}.py"
    if len(parts) == 1:
        return f"tests/{module}.py"
    return None


def _deliverable_draft(task: dict[str, Any], verifies: dict[str, Any]) -> dict[str, Any]:
    paths: dict[str, set[str]] = {}
    gaps = []
    for ac_id in task["ac_refs"]:
        path = _deliverable_path(verifies.get(ac_id))
        if path is None:
            gaps.append(f"{ac_id} 的 verify 命令无法推导交付物路径")
        else:
            paths.setdefault(path, set()).add(ac_id)
    draft = {}
    if paths:
        draft["deliverables"] = [
            {"id": f"D-{index:02d}", "kind": "artifact", "name": path,
             "req_refs": list(task["req_refs"]), "ac_refs": sorted(paths[path])}
            for index, path in enumerate(sorted(paths), start=1)
        ]
    if gaps:
        draft["deliverable_gaps"] = gaps
    return draft


def propose(prd: dict[str, Any], plan: dict[str, Any], milestone: str) -> dict[str, Any]:
    mapping = plan.get("requirement_milestone") or {}
    reqs = [req for req, m in mapping.items() if m == milestone]
    if not reqs:
        raise ValueError(f"{milestone} 没有需求")
    by_id = {item["req_id"]: item for item in prd.get("requirements") or []}
    verifies = {item["ac_id"]: item.get("verify") for item in prd.get("acceptance") or []}
    tasks = []
    for index, req in enumerate(sorted(reqs), start=1):
        item = by_id.get(req) or {}
        task = {
            "task_id": f"T{index:02d}",
            "title": (item.get("statement") or req)[:40],
            "req_refs": [req],
            "ac_refs": list(item.get("acceptance") or []),
            "depends_on": [f"T{index - 1:02d}"] if index > 1 else [],
        }
        task.update(_deliverable_draft(task, verifies))
        tasks.append(task)
    return {"milestone": milestone, "tasks": tasks}
