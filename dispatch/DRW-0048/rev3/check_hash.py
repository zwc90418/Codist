"""只读核对：正本图纸 hash 与账本登记的 rev3 hash 是否一致。"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import drawing_schema  # noqa: E402

text = (ROOT / "drawings" / "DRW-0048.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
canonical = drawing_schema.drawing_hash(block)
registered = block["confirmation"]["drawing_hash"]

ledger = (ROOT / "ledger" / "current.jsonl").read_text(encoding="utf-8").splitlines()
event = None
for line in ledger:
    row = json.loads(line)
    if row.get("type") == "drawing.validated" and row.get("payload", {}).get("drawing_id") == "DRW-0048":
        if row["payload"].get("revision") == 3:
            event = row

print(json.dumps({
    "revision": block["revision"],
    "canonical_hash": canonical,
    "confirmation_hash": registered,
    "ledger_seq": event["seq"] if event else None,
    "ledger_hash": event["payload"]["drawing_hash"] if event else None,
    "match": event is not None and event["payload"]["drawing_hash"] == canonical == registered,
}, ensure_ascii=False, indent=2))
