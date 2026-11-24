"""Dump exact codepoints of the two remaining suspect lines (read-only)."""

import io
import sys

sys.stdout.reconfigure(encoding="utf-8")
lines = io.open("dispatch/M8/OPS-LOG.md", encoding="utf-8").read().splitlines()
for idx in (874, 875):
    ln = lines[idx]
    print(f"--- line {idx + 1} len={len(ln)}")
    print(repr(ln))
