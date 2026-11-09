"""R1：更新 docs/MILESTONES.draft.md 的 codist-milestones 块（rev29/arch15 + M5B）。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DRAFT = ROOT / "docs" / "MILESTONES.draft.md"
MARKER = "```codist-milestones"
CLOSE = "\n```"


def main() -> int:
    text = DRAFT.read_text(encoding="utf-8")
    start = text.index(MARKER) + len(MARKER)
    end = text.index(CLOSE, start)
    raw = text[start:end]
    data = json.loads(raw)
    assert json.dumps(data, ensure_ascii=False, indent=2) == raw.strip(), "round-trip differs"

    data["prd"] = {
        "id": "PRD-0001",
        "rev": 29,
        "hash": "be5724e2fc2ac48bf4f40b84b541bd27590620fa42d3c799bd2a41e063c796c0",
    }
    data["arch"] = {
        "id": "ARCH-0001",
        "rev": 15,
        "hash": "7493a4dbd4fc6001aaa042a911ec36ee2c624a263eedb7cdfa27f0245de71659",
    }
    milestones = data["milestones"]
    assert not any(item["id"] == "M5B" for item in milestones)
    for item in milestones:
        if item["id"] == "M6":
            item["after"] = ["M5B"]
    m5b = {
        "id": "M5B",
        "title": "修复轮：图纸静态检查与契约格式",
        "after": ["M5"],
        "from_state": "图纸静态判据薄弱：8 条评审发现本该机器挡，却要靠人抓",
        "to_state": "7 条图纸/架构判据落地；存量图按生效点只读兼容，不被回溯打红",
        "req_refs": [f"REQ-{n:03d}" for n in range(117, 124)],
    }
    index = next(i for i, item in enumerate(milestones) if item["id"] == "M6")
    milestones.insert(index, m5b)
    data["scale_hint"]["rationale"] = (
        "123 条 REQ 按平均 17% 推导出 6 个里程碑（ceil(100/17)=6）；X% 只用于推导个数，"
        "不是每个里程碑的硬指标：实际切成 M1 32 / M2 24 / M3 17 / M4 12 / M5 7 / M5B 7 / M6 24 条。"
    )
    DRAFT.write_text(
        text[:start] + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + text[end:],
        encoding="utf-8",
    )
    print("draft updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
