"""对照：把 pin 退回 rev32 的临时副本，看 `check` 是否还能过（应报工作稿是 rev33）。"""

from __future__ import annotations

import json
from pathlib import Path

SRC = Path("docs/MILESTONES.draft.md")
OUT = Path("dispatch/MILESTONES-REV23/work/check-with-rev32-pin.md")
FENCE = "```codist-milestones\n"
CLOSE = "\n```"
REV32 = {
    "id": "PRD-0001",
    "rev": 32,
    "hash": "ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a",
}


def main() -> int:
    text = SRC.read_text(encoding="utf-8")
    head, rest = text.split(FENCE, 1)
    body, tail = rest.split(CLOSE, 1)
    block = json.loads(body)
    block["prd"] = REV32
    OUT.write_text(head + FENCE + json.dumps(block, ensure_ascii=False, indent=2)
                   + CLOSE + tail, encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
