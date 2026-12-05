"""Report every rev/hash pin occurrence in the DRW-0025 draft (read-only)."""

import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
text = io.open("dispatch/M9/DRAW-M9A/DRW-0025.draft.md", encoding="utf-8").read()
lines = text.splitlines()

for pattern in (r'"rev":\s*39', r'"revision":\s*33', r'"rev":\s*33', r'"revision":\s*39'):
    hits = [i + 1 for i, line in enumerate(lines) if re.search(pattern, line)]
    print(f"{pattern}: {len(hits)} at {hits[:12]}")

for lineno in (16, 17):
    print(f"line {lineno}: {lines[lineno - 1][:160]}")
print("prd_hash occurrences:", text.count("35fdee149a2f34a0ed4dcf5a24304a11c84e0f8be1a88ea739973743eb84f1b5"))
print("arch_hash occurrences:", text.count("a9ee91d312f1e7609ed16d94ad9cba28e287dcbe7f42dac2fe3fa34fc75c11c1"))
