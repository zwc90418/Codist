"""Peek at the M7B impact@2 record: second_order sizes and sample contract_break rows."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "ARCH29"


def main() -> int:
    doc = json.loads((ROOT / "arch" / "impacts" / "PRD-0001.rev36__ARCH-0001.rev27.r2.json")
                     .read_text(encoding="utf-8"))
    td = doc["three_defenses"]
    so = doc["cone"]["second_order"]
    lines = [f"second_order sizes: { {k: len(v) for k, v in so.items()} }",
             f"contract_break n={len(td['contract_break'])}", "", "== first 5 rows =="]
    for row in td["contract_break"][:5]:
        lines.append(json.dumps(row, ensure_ascii=False, indent=1))
    lines.append("")
    lines.append("== verdict distribution ==")
    verdicts: dict[str, int] = {}
    kinds: dict[str, int] = {}
    for row in td["contract_break"]:
        verdicts[row.get("verdict")] = verdicts.get(row.get("verdict"), 0) + 1
        kinds[row.get("kind")] = kinds.get(row.get("kind"), 0) + 1
    lines.append(f"verdicts: {verdicts}")
    lines.append(f"kinds: {kinds}")
    lines.append("")
    lines.append(f"scope_drift: {td['scope_drift']}")
    lines.append(f"silent_degrade: {td['silent_degrade']}")
    (OUT / "precedent-defenses.txt").write_text("\n".join(lines), encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
