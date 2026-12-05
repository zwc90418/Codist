"""列出四张图的入口，看 invoke / e2e / covers 的实际形状。只读。"""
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


for p in sys.argv[1:]:
    b = block(Path(p))
    arch = b.get("architecture") or {}
    print("===", p, "rev", b.get("revision"))
    for ep in arch.get("entrypoints") or []:
        e2e = ep.get("e2e") or {}
        print(f"  {ep.get('id')} | created_by={ep.get('created_by')} | invoke={(ep.get('invoke') or '')[:75]}")
        print(f"      e2e={(e2e.get('cmd') or '')[:75]} | covers={e2e.get('covers')}")
