import re
from pathlib import Path

text = Path("dispatch/A1-DRW-0018/run/03-unittest-all.out").read_text(encoding="utf-8")
blocks = re.split(r"={70}\n", text)
for block in blocks:
    head = block.strip().splitlines()[0] if block.strip() else ""
    if head.startswith(("FAIL:", "ERROR:")):
        lines = [line for line in block.splitlines() if line.strip()]
        print("###", head)
        for line in lines[1:8]:
            print("   ", line[:220])
        print()
