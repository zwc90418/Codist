"""Probe the codist-prd machine block shape (UTF-8 output file)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "tools" / "out"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
    m = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
    block = json.loads(m.group(1))
    lines = [f"top keys: {sorted(block.keys())}"]
    for key, val in block.items():
        if isinstance(val, list):
            lines.append(f"{key}: list len={len(val)}")
            if val:
                lines.append(f"  first: {json.dumps(val[0], ensure_ascii=False)[:600]}")
        elif isinstance(val, dict):
            lines.append(f"{key}: dict keys={list(val.keys())[:12]}")
        else:
            lines.append(f"{key}: {str(val)[:120]}")
    (OUT / "prd-shape.txt").write_text("\n".join(lines), encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
