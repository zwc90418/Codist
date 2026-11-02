"""图纸骨架：从 PRD 与里程碑派生任务/依赖/交付物草稿（REQ-67）。"""

from __future__ import annotations

from typing import Any


def propose(prd: dict[str, Any], plan: dict[str, Any], milestone: str) -> dict[str, Any]:
    mapping = plan.get("requirement_milestone") or {}
    reqs = [req for req, m in mapping.items() if m == milestone]
    if not reqs:
        raise ValueError(f"{milestone} 没有需求")
    by_id = {item["req_id"]: item for item in prd.get("requirements") or []}
    tasks = []
    for index, req in enumerate(sorted(reqs), start=1):
        item = by_id.get(req) or {}
        tasks.append({
            "task_id": f"T{index:02d}",
            "title": (item.get("statement") or req)[:40],
            "req_refs": [req],
            "ac_refs": list(item.get("acceptance") or []),
            "depends_on": [f"T{index - 1:02d}"] if index > 1 else [],
        })
    return {"milestone": milestone, "tasks": tasks}
