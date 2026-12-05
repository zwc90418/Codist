"""自评审 r2 的修复：升 rev3。

只修两处会卡施工的声明形状（人工记录不再进 created、skills 不再用 modified），
并给 T01 的收口接缝补机器可判的测试合同；scope / milestone / 任务 id / AC 不动。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "dispatch/DRW-0019/block.json"
block = json.loads(PATH.read_text(encoding="utf-8"))
block["revision"] = 3

tasks = {task["task_id"]: task for task in block["tasks"]}
t03 = tasks["T03"]
created = [item for item in t03["declarations"]["created"] if item.get("path") != "dispatch/M6/manual.jsonl"]
created.extend([
    {"path": "skills/codist-router/SKILL.md", "reason": "AC-47 的路由片（≤50 行，新建）"},
    {"path": "skills/codist-requirements/SKILL.md", "reason": "AC-47 的记需求片（新建）"},
    {"path": "skills/codist-prd/SKILL.md", "reason": "AC-47 的出 PRD 片（新建）"},
    {"path": "skills/codist-review/SKILL.md", "reason": "AC-47 的评审片（新建）"},
    {"path": "skills/codist-supervisor/SKILL.md", "reason": "AC-47 的督导片（新建）"},
])
t03["declarations"]["created"] = created
t03["declarations"].pop("modified", None)
for deliverable in t03["deliverables"]:
    if deliverable["id"] == "D-12":
        deliverable["shape"] = (
            "五片 skill 与一片路由：新建 router（≤50 行）与 requirements/prd/review/supervisor "
            "四片（各≤200 行）；出图片复用既有 skills/codist-drawing/SKILL.md（76 行）。"
            "每片只写此刻做什么、不复制契约，写明一次只加载一片"
        )
    if deliverable["id"] == "D-10":
        deliverable["infrastructure"]["reason"] = (
            "人工判定记录属证据（与 receipt 同类），由督导在 M6 收口前写；"
            "不进 created，因为 forbidden 把 dispatch/** 划为实现禁区"
        )

t01 = tasks["T01"]
for deliverable in t01["deliverables"]:
    if deliverable["id"] == "D-06":
        deliverable["shape"] = (
            "ClosureGate 与 P2OpenBlocks：p1/p2 未关闭拒绝收口、p3 未转欠账拒绝、"
            "只在 review.md 写过不算；接缝用例调真实 closure.run_cases 并注入假下游执行器，"
            "断言未清 p1/p2 时执行器一次都没跑"
        )

PATH.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("rev", block["revision"], "t03 created", len(created), "modified?",
      "modified" in t03["declarations"])
