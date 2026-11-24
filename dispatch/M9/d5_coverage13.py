"""按 astra r2 的 P2 修正 coverage.json 里 #13 的 out_of_scope 理由（只改理由文本）。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COVERAGE = ROOT / "reqdiscuss" / "codist" / "coverage.json"
KEY = "codist/2026-11-24-m9-supervisor#13"

REASON = (
    "决策记录（8 项拍板），非独立需求；各项承接处逐一指明：队列载体→REQ-173；"
    "PRD 代签口径→REQ-178（并与 REQ-72 同口径）；ARCH 硬拦窄口径→REQ-178；Push 仅 DSH→REQ-174；"
    "claims 不退役改机械迁移→OPS-LOG §36.1 与 scripts/claims_migrate.py（不进 PRD 条款）；"
    "零行为抽模块→ARCH rev33 已登记的 4 个 existing 模块"
    "（process_tree/worker_prompt/worker_budget/drawing_archive，见 OPS-LOG §34）；"
    "治理税→ARCH rev33 的 supervisor.handover 事件与后续施工轮的新错误码；提交时机→OPS-LOG §36.4。"
)


def main() -> int:
    data = json.loads(COVERAGE.read_text(encoding="utf-8"))
    entry = data["anchors"][KEY]
    assert entry["verdict"] == "out_of_scope", entry
    entry["reason"] = REASON
    COVERAGE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print("updated", KEY, "len", len(REASON))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
