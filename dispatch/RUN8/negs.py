"""列出某张图的接线负例（只读）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

FENCE = "`" * 3


def block(path: Path) -> dict:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip().startswith(FENCE + "codist-drawing"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == FENCE)
    return json.loads("\n".join(lines[start + 1:end]))


want = sys.argv[1]
only = sys.argv[2] if len(sys.argv) > 2 else None
b = block(Path(want))
for w in (b.get("architecture") or {}).get("wiring") or []:
    n = w.get("negative") or {}
    code = n.get("error_code")
    if only and code != only:
        continue
    print(f"{w.get('id')} {w.get('from')} -> {w.get('to')} | code={code} | {(n.get('cmd') or '')[:90]}")
