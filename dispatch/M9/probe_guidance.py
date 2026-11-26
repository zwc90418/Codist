"""在重启督导之前，直接用同一台校验器验一遍我刚写的指导，避免再浪费一轮。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from codist import supervisor_preview  # noqa: E402

raw = (ROOT / "drawings/DRW-0028.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", raw, re.S).group(1))
task = next(t for t in block["tasks"] if t["task_id"] == "T01")
text = (ROOT / "dispatch/DRW-0028/T01/task_guidance.md").read_text(encoding="utf-8")
try:
    out = supervisor_preview.validate_task_guidance(text, block, task)
except Exception as exc:  # noqa: BLE001 - 探针要看到具体错误码
    print("REJECTED:", getattr(exc, "code", type(exc).__name__), getattr(exc, "detail", str(exc)))
    raise SystemExit(1)
print("ACCEPTED, final bytes:", len(out.encode("utf-8")))
