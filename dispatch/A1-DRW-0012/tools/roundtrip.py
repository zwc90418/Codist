"""Round-trip check: does the drawing's JSON block survive json.dumps(indent=2)?"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

BLOCK = re.compile(r"(```codist-drawing\n)(.*?)(\n```)", re.S)


def main(path: str) -> int:
    text = Path(path).read_text(encoding="utf-8")
    match = BLOCK.search(text)
    assert match, "no block"
    raw = match.group(2)
    block = json.loads(raw)
    rebuilt = json.dumps(block, ensure_ascii=False, indent=2)
    print("identical:", rebuilt == raw)
    if rebuilt != raw:
        left = raw.splitlines()
        right = rebuilt.splitlines()
        print("lines", len(left), len(right))
        for index, (a, b) in enumerate(zip(left, right)):
            if a != b:
                print("first diff at", index + 1)
                print("orig:", a[:160])
                print("new :", b[:160])
                break
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
