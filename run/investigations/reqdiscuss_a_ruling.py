"""Append the operator's 2026-11-27 A ruling to the discussion record and judge the new anchor.

REQ-142's rewritten clause must point at a real discussion anchor (AGENTS: the discussion
record is the only input source for the PRD). Astra r1 flagged exactly this gap (P1-3).
"""
import json
from pathlib import Path

ROOT = Path(r"F:\codist")
DOC = ROOT / "reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md"
COVERAGE = ROOT / "reqdiscuss/codist/coverage.json"
TITLE = "补充：修复轮增量评审的前报口径（操作员 2026-11-27 裁定 A，承载 `REQ-142`）"
anchor_doc = "codist/2026-11-23-m8-worker-review-channels"

text = DOC.read_text(encoding="utf-8")
headings = [line for line in text.splitlines() if line.startswith("## ")]
ordinal = len(headings) + 1
anchor = f"{anchor_doc}#{ordinal:02d}"
print("existing ## count:", len(headings), "-> new anchor", anchor, "title", TITLE)

if TITLE in text:
    print("section already present")
else:
    section = f"""
## {TITLE}

- 现象：codist 里每个修复轮都是新派发（新 `dispatch_id`），而 rev40 的 `REQ-142` 把 delta 前报限定为「同派发同任务上份落盘报告」，于是修复轮永远落在第 1 轮 / baseline，整份任务 diff 反复全量重审。账本实证：代码评审 27 条全为 `mode=baseline / round=1`，delta 记录 0 条。
- 裁定（操作员 2026-11-27，A）：**修复轮沿用同任务的增量评审**，不再全量重审；口径改写为「delta 前报取同一任务最近一份已落盘报告」。
- 取代关系：本节**取代** `#05` 里「前报限于本次派发」的旧口径。旧口径只保留为同派发内的默认形态（同一派发内连轮评审仍绑紧邻上一轮），不再是唯一形态。
- 权威归属：前报由**工具**按「同一任务的发布顺序」唯一确定，调用方不得自行改选更早一轮，跳轮一律拒绝；判定只用可复核事实（任务坐标、报告自身的轮次、该任务已发布报告的最近一份），不采信调用方给的轮次，也不用文件时间或摘要相等代替发布顺序。
- 不做的事：历史 27 条 baseline 记录不改写（它们合规于旧口径）；不为跨派发另造一套并行机制，避免两条真值。
"""
    if not text.endswith("\n"):
        text += "\n"
    DOC.write_text(text + section, encoding="utf-8")
    print("appended section, bytes now", DOC.stat().st_size)

coverage = json.loads(COVERAGE.read_text(encoding="utf-8"))
entry = coverage["anchors"].get(anchor)
print("existing coverage entry:", json.dumps(entry, ensure_ascii=False))
coverage["anchors"][anchor] = {
    "title": TITLE,
    "target": "REQ-142",
    "verdict": "prd",
}
COVERAGE.write_text(json.dumps(coverage, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("coverage written, anchors:", len(coverage["anchors"]))
