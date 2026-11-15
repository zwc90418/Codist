"""Build a probe drawing from DRW-0019 to learn which gates fire for M7/rev32/rev18.

Read-only w.r.t. the repo: writes only dispatch/DRW-0020/run/probe.md.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(".")
SRC = ROOT / "drawings" / "DRW-0019.md"
OUT = ROOT / "dispatch" / "DRW-0020" / "run" / "probe.md"

PRD_HASH = "ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a"
ARCH_HASH = "fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a"

text = SRC.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
block["drawing_id"] = "DRW-0020"
block["revision"] = 1
block["milestone"] = "M7"
block["prd"] = {"id": "PRD-0001", "rev": 32, "hash": PRD_HASH}
block["architecture"]["arch"] = {
    "arch_id": "ARCH-0001",
    "revision": 18,
    "hash": ARCH_HASH,
}
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-16T02:30:00+08:00",
    "capability_ref": "probe",
    "drawing_hash": "0" * 64,
}
body = "```codist-drawing\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n```\n"
OUT.write_text("# probe\n\n" + body, encoding="utf-8")
print("wrote", OUT)
