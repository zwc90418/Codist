"""Find which guidance lines the validator rejects (per-line probe)."""
import io
import json
import re
import sys
from pathlib import Path

root = Path(".").resolve()
sys.path.insert(0, str(root / "src"))
from codist import supervisor_preview as sp  # noqa: E402
from codist import drawing_parse  # noqa: E402

fence = chr(96) * 3
text = io.open("drawings/DRW-0031.md", encoding="utf-8").read()
block = json.loads(re.search(fence + r"codist-drawing\n(.*?)\n" + fence, text, re.S).group(1))
task = block["tasks"][0]
lines = io.open(sys.argv[1], encoding="utf-8").read().splitlines()
for index, line in enumerate(lines, 1):
    try:
        sp.validate_task_guidance(line + "\n", block, task)
    except Exception as exc:  # noqa: BLE001
        print(index, "REJECT", exc)
print("done", len(lines))
