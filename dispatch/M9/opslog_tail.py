"""Dump OPS-LOG tail lines with repr to find escape-split lines (read-only)."""

import io
import sys

sys.stdout.reconfigure(encoding="utf-8")
lines = io.open("dispatch/M8/OPS-LOG.md", encoding="utf-8").read().splitlines()
start = int(sys.argv[1]) if len(sys.argv) > 1 else 830
for idx in range(start - 1, len(lines)):
    print(f"{idx + 1:>4}| {lines[idx]!r}")
