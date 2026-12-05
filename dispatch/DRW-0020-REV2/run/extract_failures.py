"""Extract unittest failure blocks for analysis."""
from __future__ import annotations

import pathlib
import re

text = pathlib.Path("run/04-unittest-all.out").read_text(encoding="utf-8", errors="replace")
blocks = re.split(r"(?=^={70}$)", text, flags=re.M)
for block in blocks:
    if "FAIL:" in block or "ERROR:" in block:
        lines = block.strip().splitlines()
        print("\n".join(lines[:40]))
        print("\n" + "=" * 100 + "\n")
