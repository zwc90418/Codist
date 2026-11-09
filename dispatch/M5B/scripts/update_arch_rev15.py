"""R1：ARCH rev15（跟随 PRD rev29 重钉）。只改 arch/ARCH-0001.md 与占位记录。

组件 req_refs 要 arch@4 支持，本脚本不动 components；那是 M5B 施工（R2）的事。
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ARCH = ROOT / "arch" / "ARCH-0001.md"
REGISTRY = ROOT / "prd" / "REGISTRY.json"
PLACEHOLDER = ROOT / "reviews" / "ARCH-0001.rev15.placeholder.json"
MARKER = "```codist-arch"
CLOSE = "\n```"
NOW = datetime.now(timezone(timedelta(hours=8))).isoformat(timespec="seconds")


def main() -> int:
    text = ARCH.read_text(encoding="utf-8")
    start = text.index(MARKER) + len(MARKER)
    end = text.index(CLOSE, start)
    block_text = text[start:end]
    data = json.loads(block_text)
    assert json.dumps(data, ensure_ascii=False, indent=2) == block_text.strip(), "round-trip differs"
    assert data["revision"] == 14, data["revision"]

    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    latest = [item for item in registry["entries"] if item["revision"] == 29]
    assert latest, "PRD rev29 尚未注册"
    prd_hash = latest[-1]["prd_hash"]
    assert prd_hash == "be5724e2fc2ac48bf4f40b84b541bd27590620fa42d3c799bd2a41e063c796c0", prd_hash

    data["revision"] = 15
    data["title"] = "codist 的系统架构（rev15：跟随 PRD rev29 重钉，7 条图纸静态判据的需求牵引）"
    data["prd"] = {"id": "PRD-0001", "rev": 29, "hash": prd_hash}
    data["confirmation"] = {
        "by": "supervisor",
        "at": NOW,
        "capability_ref": "operator@2026-11-09:authorize-M5B-rev29",
        "reason": "只跟随 PRD rev29 重钉 pin；组件、层、模块、选型与 ADR 未改。组件 req_refs 待 arch@4 在 M5B 施工落地。",
    }
    ARCH.write_text(
        text[:start] + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + text[end:],
        encoding="utf-8",
    )

    from sys import path

    path.insert(0, str(ROOT / "src"))
    from codist.arch_schema import content_digest

    digest = content_digest(data)
    PLACEHOLDER.write_text(json.dumps({
        "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": 15, "hash": digest},
        "at": NOW,
        "created_by": "supervisor",
        "prompt": "ARCH-0001 rev15 只跟随 PRD rev29 重钉，尚未独立评审。占位不等于评审。",
        "reason": "rev15 只改 prd pin 与 confirmation；组件 req_refs 与 arch@4 在 M5B 施工后由下一版登记。",
        "schema": "codist/placeholder@1",
        "target_milestone": "M5B",
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("arch rev15 hash", digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
