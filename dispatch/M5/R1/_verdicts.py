"""Supervisor-only: D1/D3 收紧不进本轮 PRD（#02/#04 改判 out_of_scope）。"""

from __future__ import annotations

import json
from pathlib import Path

DOC = "codist/2026-11-07-coldstart-gaps"
REASONS = {
    f"{DOC}#02": (
        "D1 的机器化（技术选型必须写复用判定）要改 AC-111 的判据，会命中 DRW-0014 的 scope，"
        "而该图没有复用判定的字段校验——重钉等于假绿。收紧随 M5 一起落：M5 加字段校验 → "
        "改 AC-111 → 重钉 DRW-0014。清单见 docs/TODO.md「随 M5 一起落的六处 AC 收紧」。"
    ),
    f"{DOC}#04": (
        "D3 的留痕（声明替换、过解析门、账本记录替换条数）要改 AC-81 的判据，会命中 DRW-0005 "
        "与 REQ-62 的 scope，而该图没有替换声明机制——重钉等于假绿。收紧随 M5 一起落："
        "M5 加替换声明 → 改 AC-81 → 重钉 DRW-0005。清单见 docs/TODO.md 同一节。"
    ),
}


def fix_coverage() -> None:
    path = Path("reqdiscuss/codist/coverage.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    anchors = data["anchors"]
    for anchor, reason in REASONS.items():
        entry = anchors[anchor]
        entry.pop("target", None)
        entry["verdict"] = "out_of_scope"
        entry["reason"] = reason
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )


def fix_claims() -> None:
    path = Path("reqdiscuss/codist/claims.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    claims = data["claims"]
    for anchor, reason in REASONS.items():
        for key, entry in claims.items():
            if entry.get("anchor") != anchor:
                continue
            entry.pop("target", None)
            entry["verdict"] = "out_of_scope"
            entry["reason"] = reason
            entry.pop("note", None)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )


def main() -> int:
    fix_coverage()
    fix_claims()
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
