"""一次性：写里程碑提案（含机器块）。"""

import json
from pathlib import Path

from codist.prd_parse import parse_document

fence = "`" * 3
prd_block, findings = parse_document(Path("prd/PRD-0001.md").read_text(encoding="utf-8"))
assert prd_block is not None and not findings
from codist.canonical import prd_hash

spec = [
    (
        "M1", "地基与契约", [],
        "空仓库，只有工具骨架",
        "讨论、PRD、里程碑、图纸四段都能跑通",
        ["REQ-%02d" % i for i in (1, 2, 3, 4, 5)]
        + ["REQ-%02d" % i for i in range(20, 29)]
        + ["REQ-37", "REQ-41", "REQ-42", "REQ-43", "REQ-44", "REQ-45", "REQ-46"],
    ),
    (
        "M2", "变更与预算", ["M1"],
        "图能出，但一动工就改不了",
        "图能改、能插 repair、预算到顶会跳闸",
        ["REQ-34", "REQ-35", "REQ-36", "REQ-38", "REQ-39"],
    ),
    (
        "M3", "施工闭环", ["M2"],
        "任务都还停在 pending",
        "一个任务能走到 completed（假 worker）",
        ["REQ-06", "REQ-07", "REQ-09", "REQ-10", "REQ-40"],
    ),
    (
        "M4", "评审闭环", ["M3"],
        "任务到 completed 就停住",
        "同一任务被评审收口到 accepted，整轮离线跑通",
        ["REQ-%02d" % i for i in range(12, 19)],
    ),
    (
        "M5", "督导与裁决", ["M4"],
        "每一步都要人手推",
        "无人值守跑完一轮，争议按三段走完",
        ["REQ-08", "REQ-11", "REQ-19"],
    ),
    (
        "M6", "接入与汇报", ["M5"],
        "只有源码，没有交付形态",
        "新项目只凭 skill 就能接入并跑完整个流程",
        ["REQ-%02d" % i for i in range(29, 34)],
    ),
]

block = {
    "schema": "codist/milestones@1",
    "prd": {"id": prd_block["prd_id"], "rev": prd_block["revision"], "hash": prd_hash(prd_block)},
    "milestones": [
        {
            "id": mid,
            "title": title,
            "after": after,
            "from_state": start,
            "to_state": goal,
            "req_refs": refs,
        }
        for mid, title, after, start, goal, refs in spec
    ],
}

rows = "\n".join(
    f"| {m['id']} | {m['title']} | {m['from_state']} | {m['to_state']} | {len(m['req_refs'])} |"
    for m in block["milestones"]
)
body = f"""# 里程碑划分提案

六个里程碑，46 条需求全部有归属。M1 覆盖的是"能让整条流程跑通"的那一批；图纸侧的
产品级校验（L1 关系层、干跑门禁、字段互指）也在 M1，但 M1 的图纸会分多张出，
第一张只覆盖跑通所必需的部分。

| 里程碑 | 名称 | 起点 | 目标 | 需求数 |
|---|---|---|---|---|
{rows}

划分是图纸的输入：确认之后由校验器写 `docs/plan.milestones.json`，图纸的 `milestone`
只能是这里面已确认的一个。

"""

text = body + fence + "codist-milestones\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n" + fence + "\n"
Path("docs/MILESTONES.draft.md").write_text(text, encoding="utf-8", newline="\n")
print("milestones", len(block["milestones"]), "reqs", sum(len(m["req_refs"]) for m in block["milestones"]))
