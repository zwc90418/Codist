"""plan.milestones.json rev21：插入 M5C、重写 M6、新增 M7/M8，并重排需求归属。"""

from __future__ import annotations

import json
import pathlib

PATH = pathlib.Path(r"F:\codist\docs\plan.milestones.json")
PRD_HASH = "c2b9b9bbdfa1f46efc98dc698394f85736c6a842be850d9dfe85dfba4c6a9458"

data = json.loads(PATH.read_text(encoding="utf-8"))

data["prd"] = {"id": "PRD-0001", "rev": 30, "hash": PRD_HASH}

by_id = {item["id"]: item for item in data["milestones"]}
by_id["M5C"] = {
    "after": ["M5B"],
    "id": "M5C",
    "scope": "图纸契约提升：两条误报规则修正与 @7 生效点",
    "from_state": "@7 可注册但两条静态规则误报（RUN5 实测 143+79 条），冷启动图纸被判死",
    "to_state": "技术选型只认显式声明、created 文件免方法级 AST；首次注册强制 @7 且存量不回溯；RUN6 收据证明七条规则可用",
}
by_id["M6"] = {
    "after": ["M5C"],
    "id": "M6",
    "scope": "四类制品评审：工具、契约、门禁与通道",
    "from_state": "评审仍是人工占位与手工 codex 会话，四类制品没有统一评审契约",
    "to_state": "PRD/ARCH/里程碑/图纸各有 baseline+delta 通路；P0/P1 挡派工、P2 记收口债；argue 只占位；全局通道与探针可用",
}
by_id["M7"] = {
    "after": ["M6"],
    "id": "M7",
    "scope": "督导运行时：tick、预算、裁决与 repair",
    "from_state": "评审能挡，但没有当班督导执行裁决、重试与 repair 插入",
    "to_state": "REQ-08/11 落地：tick 调度、重试预算、findings 裁决、repair 插入与会话交接可离线跑通",
}
by_id["M8"] = {
    "after": ["M7"],
    "id": "M8",
    "scope": "代码三遍评审：复用制品评审骨架",
    "from_state": "只有制品评审，代码改动没有评审通路",
    "to_state": "REQ-12/13/14/16/17 的三遍代码评审复用 M6 的类型/通道/报告骨架并接上真实 diff 与运行证据",
}
order = ["M1", "M2", "M3", "M4", "M5", "M5B", "M5C", "M6", "M7", "M8"]
data["milestones"] = [by_id[key] for key in order]

mapping = data["requirement_milestone"]
for req_id in ("REQ-08", "REQ-11"):
    mapping[req_id] = "M7"
for req_id in ("REQ-12", "REQ-13", "REQ-14", "REQ-16", "REQ-17"):
    mapping[req_id] = "M8"
for number in range(124, 127):
    mapping[f"REQ-{number}"] = "M5C"
for number in range(127, 140):
    mapping[f"REQ-{number}"] = "M6"

data["scale_hint"] = {
    "base": "req_ac_count",
    "derived_count": 7,
    "mode": "percent",
    "percent": 15,
    "rationale": (
        "139 条 REQ 按平均 15% 推导 7 个里程碑；实际切成 M1 32 / M2 24 / M3 17 / M4 12 / "
        "M5 7 / M5B 7 / M5C 3 / M6 27 / M7 2 / M8 5。M5C 与 M5B 是插入的修复轮，不计入推导。"
    ),
}

PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("milestones", [item["id"] for item in data["milestones"]], "reqs", len(mapping))
