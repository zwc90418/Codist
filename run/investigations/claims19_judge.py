"""Judge the five clauses of the new discussion section #19 (operator ruling A)."""
import json
from pathlib import Path

ROOT = Path(r"F:\codist")
CLAIMS = ROOT / "reqdiscuss/codist/claims.json"
base = "codist/2026-11-23-m8-worker-review-channels#19"
data = json.loads(CLAIMS.read_text(encoding="utf-8"))
rows = {
    f"{base}#c01": {"verdict": "prd", "target": "REQ-142",
                    "reason": "现象（修复轮恒为第 1 轮/baseline）是本次改口径的事实依据。"},
    f"{base}#c02": {"verdict": "prd", "target": "REQ-142",
                    "reason": "操作员裁定 A 本身：修复轮沿用同任务增量评审。"},
    f"{base}#c03": {"verdict": "prd", "target": "REQ-142",
                    "reason": "取代 #05 的「同派发」旧口径，同派发连轮仍保留为默认形态。"},
    f"{base}#c04": {"verdict": "prd", "target": "REQ-142",
                    "reason": "权威归属：前报由工具按任务发布顺序唯一确定，调用方不得改选、不得跳轮。"},
    f"{base}#c05": {"verdict": "out_of_scope",
                    "reason": "明确不做：不改写历史 27 条 baseline 记录；不为跨派发另造并行机制（避免两条真值）。"},
}
for key, value in rows.items():
    entry = data["claims"].get(key)
    assert entry is not None, key
    entry.update(value)
    print(key, "->", value["verdict"], value.get("target", ""))
CLAIMS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("written", CLAIMS.stat().st_size)
