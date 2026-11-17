"""Stamp ``confirmation`` on ``drawings/DRW-0011.md`` rev2.

``drawing_hash`` excludes ``confirmation``, so stamping after the content is final
keeps the hash stable.  Run from the repo root::

    py dispatch/A1-DRW-0011/tools/stamp_confirmation.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing_parse import parse_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402

TARGET = ROOT / "drawings" / "DRW-0011.md"
AT = "2026-11-18T03:05:00+08:00"
CAPABILITY_REF = (
    "operator@2026-11-18T02:50+08:00:A1-continue-DRW-0011#milestone-override"
)


def main() -> int:
    text = TARGET.read_text(encoding="utf-8")
    block, problems = parse_document(text)
    if block is None or problems:
        raise SystemExit(f"stamp_confirmation: unreadable block: {problems}")
    if block.get("drawing_id") != "DRW-0011" or block.get("revision") != 2:
        raise SystemExit("stamp_confirmation: expected DRW-0011 rev2")
    digest = drawing_hash(block)
    block["confirmation"] = {
        "by": "supervisor",
        "at": AT,
        "capability_ref": CAPABILITY_REF,
        "drawing_hash": digest,
    }
    body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
    header = text.split("```codist-drawing", 1)[0]
    TARGET.write_text(
        header + "```codist-drawing\n" + body + "```\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"drawing_hash={digest}")
    print(f"bytes={TARGET.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
