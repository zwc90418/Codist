import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else "run/05-unittest-all.out"
text = open(path, encoding="utf-8", errors="replace").read()
parts = re.split(r"\n={70}\n", text)
current = None
for block in parts:
    lines = block.splitlines()
    first = lines[0] if lines else ""
    if first.startswith("FAIL:") or first.startswith("ERROR:"):
        current = first
        print("### " + first)
        continue
    if current is None:
        continue
    body = [line.strip() for line in lines if line.strip()]
    for line in body:
        if line.startswith(("AssertionError", "Error:", "File \"")):
            print("   " + line[:300])
    print()
    current = None
