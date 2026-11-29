"""DRW-0045 草稿：pin 到 PRD rev47、按 r3 的评审注记改 rubric 归属、重写占位。"""

import json
from datetime import datetime
from pathlib import Path

from codist import drawing_schema, review_placeholder

PATH = Path("dispatch/M9/DRAW-0045/DRW-0045.draft.md")
FENCE = "```codist-drawing\n"
PRD_REV, PRD_HASH = 47, "71a06c7ec40ebb6caaf55e0275a4fb045fd86f8bb7c95502084fe720d1739ae9"
OLD_HASH = "e5c333f1c71a7132d8bf8202c9c2c4b9dfec78c199c3ef10ce29a772da098b1c"

text = PATH.read_text(encoding="utf-8")
start = text.index(FENCE) + len(FENCE)
end = text.index("\n```", start)
prose, block = text[:start], json.loads(text[start:end])

prose = prose.replace(
    "| 需求 | `REQ-182`（评审执行位置：worker 只触发、宿主执行；通道/模型/rubric 仍由 agents.json 决定，报告只读绑定哈希） |",
    "| 需求 | `REQ-182`（评审执行位置：worker 触发、宿主执行；组/模型仍由 agents.json 决定、rubric 沿用 review 的固定 rubric，报告只读绑定哈希） |",
)
prose = prose.replace(
    f"| PRD | `PRD-0001` rev45（`{OLD_HASH}`） |",
    f"| PRD | `PRD-0001` rev{PRD_REV}（`{PRD_HASH}`） |",
)

block["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
block["tasks"][0]["traces"]["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
for item in block["tasks"][0]["expected"]:
    if item["id"] == "X-01":
        item["assert"] = (
            "评审仍由 worker 触发、宿主执行：组与模型仍由 agents.json 决定、rubric 沿用既有 review 的固定 "
            "review_schema.RUBRIC（不是 agents.json 字段）；worker 侧只写 task/dispatch_id/run_id/round/type，"
            "不接受组、模型、rubric 或报告路径；宿主在启动评审前校验 run_id 与当前执行一致、轮次不超过 "
            "max_self_review_rounds，不匹配即拒且不启动进程。"
        )
PATH.write_text(prose + json.dumps(block, ensure_ascii=False, indent=2) + text[end:],
                encoding="utf-8", newline="\n")

digest = drawing_schema.drawing_hash({k: v for k, v in block.items() if k != "confirmation"})
placeholder = review_placeholder.make_placeholder(
    "drawing", "DRW-0045", 1, digest,
    reason="M9 收口修复（REQ-182/AC-208）：评审桥图纸 rev1 的独立评审待跑（先注册以派工，收口前补 @2 记录）",
    target_milestone="M9", created_by="supervisor",
    at=datetime.now().astimezone().isoformat(timespec="seconds"),
)
Path("reviews/DRW-0045.rev1.placeholder.json").write_text(
    json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("drawing hash", digest)
