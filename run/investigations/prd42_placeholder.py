import json
import sys
from pathlib import Path

doc = {
    "artifact": {
        "hash": "442085f355afec584398ef44debed11cad47d555bf4e36f76738d11e393cdc18",
        "id": "PRD-0001",
        "kind": "prd",
        "rev": 42,
    },
    "at": "2026-11-27T13:55:00+08:00",
    "created_by": "supervisor",
    "prompt": "此处待开发：PRD PRD-0001 rev42 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/PRD-0001.rev42.review.json，或在后续里程碑由机器化评审替代。",
    "reason": "rev42 只按 r1 独立评审（3 条 P1 + 1 条 P2）修订 REQ-142 的前报口径（改为「工具按任务发布序取最近一份」）、补讨论锚点 #19 并增补 source_refs；c11 保留待 T01 修复轮落用例；其余 180 条 REQ 与 206 条 AC 逐字不变。复审（r2）通过后落正式记录。授权：operator@2026-11-27:unattended-M9#REQ142-delta。",
    "schema": "codist/placeholder@1",
    "target_milestone": "M9",
}
path = Path(r"F:\codist\reviews\PRD-0001.rev42.placeholder.json")
path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written", path, path.stat().st_size)
