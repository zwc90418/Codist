"""Validate the R7 guidance text and, if it passes, commit it through the sanctioned writer."""
import io
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from codist import supervisor_preview  # noqa: E402

text = io.open(root / "run/investigations/r7-guidance.md", encoding="utf-8").read()
now = datetime(2026, 11, 27, 1, 20, 0, tzinfo=timezone(timedelta(hours=8)))
try:
    receipt = supervisor_preview.write_task_guidance(root, "DRW-0028", "T01", text, now=now)
except Exception as exc:  # noqa: BLE001 - surface the validator verdict verbatim
    print("REJECTED:", type(exc).__name__, getattr(exc, "code", ""), getattr(exc, "kind", ""), exc)
    raise SystemExit(1)
print("ACCEPTED", receipt.guidance_path, "sha", receipt.guidance_sha256, "hash_unchanged", receipt.hash_unchanged)
