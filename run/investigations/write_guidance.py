"""Validate a guidance file and, if it passes, commit it through the sanctioned writer.

usage: py -X utf8 run/investigations/write_guidance.py <guidance-file> [task_id] [at-iso]
"""
import io
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from codist import supervisor_preview  # noqa: E402

source = Path(sys.argv[1]).resolve()
task_id = sys.argv[2] if len(sys.argv) > 2 else "T01"
now = (datetime.fromisoformat(sys.argv[3]) if len(sys.argv) > 3
       else datetime(2026, 11, 27, 1, 37, 0, tzinfo=timezone(timedelta(hours=8))))
text = io.open(source, encoding="utf-8").read()
try:
    receipt = supervisor_preview.write_task_guidance(root, "DRW-0028", task_id, text, now=now)
except Exception as exc:  # noqa: BLE001 - surface the validator verdict verbatim
    print("REJECTED:", type(exc).__name__, getattr(exc, "code", ""), getattr(exc, "kind", ""), exc)
    raise SystemExit(1)
print("ACCEPTED", receipt.guidance_path, "sha", receipt.guidance_sha256, "hash_unchanged", receipt.hash_unchanged,
      "bytes", len(text.encode("utf-8")))
