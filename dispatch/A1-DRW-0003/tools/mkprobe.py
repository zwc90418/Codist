"""从当前图纸生成 @7 探针副本（只改 schema/revision），不改真图纸。

用法：py dispatch/A1-DRW-0003/tools/mkprobe.py <src.md> <dst.md>
"""
from __future__ import annotations

import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    src, dst = Path(argv[0]), Path(argv[1])
    text = src.read_bytes().decode("utf-8")
    text = text.replace('"schema": "codist/drawing@6"', '"schema": "codist/drawing@7"')
    text = text.replace('"revision": 16,', '"revision": 17,')
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(text.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
