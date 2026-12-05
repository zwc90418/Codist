"""列出图纸里 ref 形式入口的出边，供建模参考。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from codist.drawing import read_document  # noqa: E402


def main() -> int:
    for path in sorted((Path(__file__).resolve().parents[3] / "drawings").glob("DRW-*.md")):
        block, problems = read_document(path)
        if block is None or problems:
            continue
        refs = [
            e for e in block.get("architecture", {}).get("entrypoints", [])
            if isinstance(e, dict) and "ref" in e
        ]
        if not refs:
            continue
        print(path.name)
        for entry in refs:
            eid = entry.get("id")
            outs = [
                (w.get("from"), w.get("to")) for w in block["architecture"].get("wiring", [])
                if w.get("from") in (eid, f"entrypoint:{eid}")
            ]
            print(" ", eid, entry.get("ref", {}).get("drawing_id"), outs)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
