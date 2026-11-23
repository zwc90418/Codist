import pathlib
import re

text = pathlib.Path("dispatch/M8/full-suite-1.out").read_text(encoding="utf-8", errors="replace")
blocks = re.split(r"^(?=FAIL: |ERROR: )", text, flags=re.M)
for block in blocks[1:]:
    lines = block.splitlines()
    head = lines[0]
    # last 12 lines contain the traceback tail
    print("=" * 20)
    print(head)
    for line in lines[-14:]:
        print("   ", line[:200])
