import json
from pathlib import Path

doc = {
    "artifact": {
        "hash": "ccf7709df83952d0c761c6ea4a9ce7bca001a7028da24e1d0000bf3d1808c131",
        "id": "PRD-0001",
        "kind": "prd",
        "rev": 41,
    },
    "at": "2026-11-27T13:42:00+08:00",
    "created_by": "supervisor",
    "prompt": "此处待开发：PRD PRD-0001 rev41 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/PRD-0001.rev41.review.json，或在后续里程碑由机器化评审替代。",
    "reason": "rev41 只改 REQ-142 的前报绑定口径（delta 前报取同任务最近一份报告，跨派发修复轮可沿用、不得跳轮）并给 AC-167 增 c11；其余 180 条 REQ 与 206 条 AC 逐字不变，goal/out_of_scope/undecided 零改动。授权：operator@2026-11-27:unattended-M9#REQ142-delta。独立复核并入 M9 收口前 astra 批次。",
    "schema": "codist/placeholder@1",
    "target_milestone": "M9",
}
p = Path(r"F:\codist\reviews\PRD-0001.rev41.placeholder.json")
p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written:", p, p.stat().st_size)
