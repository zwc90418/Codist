import json
import re
import sys
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import supervisor_preview as sp  # noqa: E402

root = Path(r"F:\codist")
text = (root / "run/investigations/r30-guidance.md").read_text(encoding="utf-8")
drawing_text = (root / "drawings/DRW-0028.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", drawing_text, re.S).group(1))
task = next(item for item in block["tasks"] if item["task_id"] == "T01")
print("drawing rev:", block["revision"])
try:
    problem = sp.validate_task_guidance(text, block, task)
    print("problem:", repr(problem))
except Exception as exc:
    print("raised:", type(exc).__name__, exc)
