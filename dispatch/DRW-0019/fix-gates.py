"""门禁第一轮修复：handover、类级入口、声明形状、已登记负例码。

只改 dispatch/DRW-0019/block.json 这份生成源，不碰受保护目录。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "dispatch/DRW-0019/block.json"
block = json.loads(PATH.read_text(encoding="utf-8"))

CAP = "dispatch/DRW-0019/prompt.md#产出要求（operator 派发本图）"
block["handover"] = [
    {"module": "review_debt", "to_drawing": "DRW-0019", "to_task": "T01", "capability_ref": CAP},
    {"module": "review_channel", "to_drawing": "DRW-0019", "to_task": "T02", "capability_ref": CAP},
    {"module": "doctor", "to_drawing": "DRW-0019", "to_task": "T03", "capability_ref": CAP},
]

arch = block["architecture"]
entries = {entry["id"]: entry for entry in arch["entrypoints"]}
entries["EP-03"]["invoke"] = "{python} -m unittest tests.test_review_policy.ReviewPrompt"
entries["EP-03"]["e2e"]["cmd"] = entries["EP-03"]["invoke"]
entries["EP-04"]["invoke"] = "{python} -m unittest tests.test_findings.P2Debt"
entries["EP-04"]["e2e"]["cmd"] = entries["EP-04"]["invoke"]
entries["EP-09"]["invoke"] = "{python} -m unittest tests.test_rules_injection.RuleBlock"
entries["EP-09"]["e2e"]["cmd"] = entries["EP-09"]["invoke"]
entries["EP-11"]["invoke"] = "{python} -m unittest tests.test_plan_report.ProgressReport"
entries["EP-11"]["e2e"]["cmd"] = entries["EP-11"]["invoke"]
entries["EP-12"]["invoke"] = "{python} -m unittest tests.test_skills_inventory.SkillInventory"
entries["EP-12"]["e2e"]["cmd"] = entries["EP-12"]["invoke"]

for new_id, task, invoke in (
    ("EP-14", "T03", "{python} -m unittest tests.test_rules_injection.RuleCheck"),
    ("EP-15", "T03", "{python} -m unittest tests.test_plan_report.ReportShape"),
):
    arch["entrypoints"].append({
        "id": new_id,
        "kind": "cli",
        "created_by": task,
        "invoke": invoke,
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": invoke, "expect_exit": 0},
    })

wiring = {edge["id"]: edge for edge in arch["wiring"]}
wiring["W-12"]["negative"]["error_code"] = "E_REQ_REF_UNKNOWN"
wiring["W-13"]["negative"]["error_code"] = "E_FIELD_MISSING"
arch["wiring"].extend([
    {
        "id": "W-14",
        "from": "entrypoint:EP-14",
        "to": "doctor#rules_check",
        "negative_case": "规则块缺 why/judge/due 或版本不可读时必须拒绝；测试内部断言拒绝成立，测试自身退 0",
        "e2e": {"cmd": "{python} -m unittest tests.test_rules_injection", "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m unittest tests.test_rules_injection.MalformedBlockProbe",
            "expect_exit": 0,
            "error_code": "E_FIELD_MISSING",
        },
    },
    {
        "id": "W-15",
        "from": "entrypoint:EP-15",
        "to": "plan#check",
        "negative_case": "报告表格缺六档状态之一时必须拒绝；测试内部断言拒绝成立，测试自身退 0",
        "e2e": {"cmd": "{python} -m unittest tests.test_plan_report", "expect_exit": 0},
        "negative": {
            "cmd": "{python} -m unittest tests.test_plan_report.MissingStageProbe",
            "expect_exit": 0,
            "error_code": "E_FIELD_MISSING",
        },
    },
])

tasks = {task["task_id"]: task for task in block["tasks"]}
tasks["T03"]["deliverables"][9]["infrastructure"]["owner"] = "T03"
tasks["T03"]["deliverables"][9]["infrastructure"]["reason"] = (
    "T03 建文件并校验形状；四个 manual 结论由督导在 M6 收口前填"
)

tasks["T02"]["declarations"]["config"] = [
    {
        "name": "review_channel.groups",
        "source": "全局 reviewer 配置",
        "default": "1 组",
        "runtime": "每次评审前加载并校验 1–5 组",
    },
    {
        "name": "review_channel.budget",
        "source": "全局 reviewer 配置",
        "default": "单次 6 次/15 分钟，worker 3 次/90 分钟",
        "runtime": "探针与退避判定时读取",
    },
]
tasks["T03"]["declarations"]["config"] = [
    {
        "name": "rules.files",
        "source": "项目根实际在用的规则文件",
        "default": "无默认；判断不了必须问人并阻塞",
        "runtime": "每次注入与 rules check 时检测",
    },
    {
        "name": "skills.limits",
        "source": "REQ-30",
        "default": "每片 200 行、路由 50 行",
        "runtime": "doctor --skills 时读取",
    },
]
tasks["T03"]["declarations"]["time"] = {
    "clock": "进度报告与规则块自检不读墙钟；报告时点由命令行注入带时区 ISO-8601",
    "tz": "Asia/Shanghai",
    "snapshot": "同一账本输入快照；两次生成逐字节相同",
}

PATH.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("patched", len(arch["entrypoints"]), "entrypoints,", len(arch["wiring"]), "wiring edges")
