"""自评审 r1 的 P2/P3 修复：升 rev2 前改机器块。

修复面：AC-42 的过期拒绝半边（EP-16/W-16/C-14/C-15）、两条 green 的 EP 引用、
五片 skill 与路由的交付物与创建/修改声明、人工记录的创建范围。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "dispatch/DRW-0019/block.json"
block = json.loads(PATH.read_text(encoding="utf-8"))
block["revision"] = 2

arch = block["architecture"]
arch["entrypoints"].append({
    "id": "EP-16",
    "kind": "cli",
    "created_by": "T03",
    "invoke": "{python} -m unittest tests.test_plan_report.StaleReport",
    "auth": "none",
    "limits": {"timeout_s": 120},
    "e2e": {"cmd": "{python} -m unittest tests.test_plan_report.StaleReport", "expect_exit": 0},
})
arch["wiring"].append({
    "id": "W-16",
    "from": "entrypoint:EP-16",
    "to": "plan#check",
    "negative_case": "内容过期但编码合法的报告必须拒绝，不能只拒绝 BOM；测试内部断言拒绝成立，测试自身退 0",
    "e2e": {"cmd": "{python} -m unittest tests.test_plan_report", "expect_exit": 0},
    "negative": {
        "cmd": "{python} -m unittest tests.test_plan_report.StaleProbe",
        "expect_exit": 0,
        "error_code": "E_CONFIRMATION_STALE",
    },
})

tasks = {task["task_id"]: task for task in block["tasks"]}
t03 = tasks["T03"]
for step in t03["steps"]:
    if step["run"]["id"] == "C-04":
        step["expect"] = "tests.test_rules_injection.RuleCheck 退出 0，EP-14 覆盖 AC-41 的过期判定"
    if step["run"]["id"] == "C-10":
        step["expect"] = "tests.test_plan_report.ReportShape 退出 0，EP-15 覆盖 AC-43 的机器半"
t03["steps"].extend([
    {
        "n": 14,
        "action": "先写红：内容过期但编码合法的报告还没有被拒绝",
        "run": {
            "id": "C-14",
            "cmd": "{python} -m unittest tests.test_plan_report.StaleReport.test_c1_stale_rejected",
            "expect_exit": 1,
        },
        "do": "先写红：StaleReport 断言合法编码但内容过期的报告被拒，当前过期判定尚未实现",
        "intent": "red",
        "expect": "AssertionError: test_c1_stale_rejected 期待 EP-16 的 plan#check 拒绝内容过期但编码合法的报告",
    },
    {
        "n": 15,
        "action": "AC-42 过期拒绝半边：合法编码但内容过期必须被拒",
        "run": {
            "id": "C-15",
            "cmd": "{python} -m unittest tests.test_plan_report.StaleReport",
            "expect_exit": 0,
        },
        "do": "跑 StaleReport：用同一输入写出旧报告后再改账本事实，--check 必须判过期并拒绝（BOM 之外的另一条反例）",
        "intent": "green",
        "expect": "tests.test_plan_report.StaleReport 退出 0，EP-16 覆盖 AC-42 的过期拒绝半边",
    },
])
t03["done_when"]["evidence"].extend(["C-14", "C-15"])
t03["expected"][3]["assert"] = (
    "AC-42：同一输入两次生成逐字节相同；--check 复算与文件一致；合法编码但内容过期必须拒绝"
)
t03["deliverables"][5]["shape"] = (
    "ProgressReport、ReportShape、StaleReport、CodeFenceProbe：逐字节一致、纯表格、六档、"
    "合法编码但内容过期拒绝、BOM/代码围栏拒绝"
)
t03["deliverables"].append({
    "id": "D-12",
    "kind": "artifact",
    "name": "skills/",
    "shape": "五片 skill 与一片路由：记需求/出 PRD/出图/评审/督导各一片且≤200 行，router≤50 行；每片只写此刻做什么、不复制契约，写明一次只加载一片；doctor --skills 读真实文件而不是夹具",
    "req_refs": ["REQ-30"],
    "infrastructure": {
        "owner": "T03",
        "reason": "AC-47 的实际制品归宿：skills/ 下的六份 SKILL.md 由 T03 负责整理，tests/fixtures/skills/ 只放反例",
    },
})
t03["declarations"]["created"].extend([
    {"path": "skills/codist-requirements/SKILL.md", "reason": "AC-47 的记需求片"},
    {"path": "skills/codist-prd/SKILL.md", "reason": "AC-47 的出 PRD 片"},
    {"path": "skills/codist-review/SKILL.md", "reason": "AC-47 的评审片"},
    {"path": "skills/codist-supervisor/SKILL.md", "reason": "AC-47 的督导片"},
    {"path": "dispatch/M6/manual.jsonl", "reason": "AC-40/43/46/47 的人工判定记录（施工轮建，督导填）"},
])
t03["declarations"]["modified"] = [
    {"path": "skills/codist-flow/SKILL.md", "reason": "AC-47 的路由片：压到≤50 行并只做路由"},
    {"path": "skills/codist-drawing/SKILL.md", "reason": "AC-47 的出图片：核对≤200 行且不含契约正文"},
]

PATH.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("rev", block["revision"], "eps", len(arch["entrypoints"]), "wiring", len(arch["wiring"]),
      "t03 steps", len(t03["steps"]))
