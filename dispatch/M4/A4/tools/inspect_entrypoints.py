"""只读探针：列出全部已注册图的入口（id / kind / invoke / created_by）。"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path("src").resolve()))

from codist.drawing_parse import parse_document  # noqa: E402


def main() -> int:
    for path in sorted(pathlib.Path("drawings").glob("DRW-*.md")):
        block, findings = parse_document(path.read_text(encoding="utf-8"))
        if block is None:
            print(f"{path.name}: PARSE FAIL")
            continue
        arch = block.get("architecture") if isinstance(block.get("architecture"), dict) else {}
        for entry in arch.get("entrypoints") or []:
            if not isinstance(entry, dict):
                continue
            ref = entry.get("ref")
            suffix = f" REF={ref}" if isinstance(ref, dict) else ""
            print(f"{block['drawing_id']} rev{block['revision']} {entry.get('id')} "
                  f"kind={entry.get('kind')} by={entry.get('created_by')} "
                  f"invoke={entry.get('invoke')}{suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
