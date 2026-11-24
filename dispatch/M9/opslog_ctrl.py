"""Report TABs and suspicious escape residue in OPS-LOG.md (read-only)."""
import io
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
lines = io.open("dispatch/M8/OPS-LOG.md", encoding="utf-8").read().splitlines()
hits = [(i + 1, ln) for i, ln in enumerate(lines) if "\t" in ln or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", ln)]
print(f"hits: {len(hits)}")
for lineno, ln in hits:
    print(lineno, repr(ln[:200]))
