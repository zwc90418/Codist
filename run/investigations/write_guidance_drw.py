"""Validate + commit dispatch/<DRW>/<T>/task_guidance.md through the sanctioned writer.

usage: py -X utf8 run/investigations/write_guidance_drw.py <file> <DRW-ID> <TASK-ID> <at-iso>
"""
import io
import sys
from datetime import datetime
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from codist import supervisor_preview  # noqa: E402

source, drawing_id, task_id, at = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4]
now = datetime.fromisoformat(at)
text = io.open(source, encoding="utf-8").read()
try:
    receipt = supervisor_preview.write_task_guidance(root, drawing_id, task_id, text, now=now)
except Exception as exc:  # noqa: BLE001 - surface the validator verdict verbatim
    print("REJECTED:", type(exc).__name__, getattr(exc, "code", ""), getattr(exc, "kind", ""), exc)
    raise SystemExit(1)
print("ACCEPTED", receipt.guidance_path, "sha", receipt.guidance_sha256,
      "hash_unchanged", receipt.hash_unchanged, "bytes", len(text.encode("utf-8")))
