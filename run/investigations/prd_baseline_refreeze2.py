"""Re-freeze the baseline pin with the real prd_hash (not the confirmation digest)."""
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist.canonical import prd_hash  # noqa: E402

ROOT = Path(r"F:\codist")
BASE = ROOT / "docs/prd-contract-baseline.json"
PRD = ROOT / "prd/PRD-0001.md"
text = PRD.read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-prd\r?\n(.*?)\r?\n```", text, re.S).group(1))
revision, content_hash = block["revision"], prd_hash(block)
print("revision:", revision, "prd_hash:", content_hash, "confirmation digest:", block["confirmation"]["digest"])
raw = BASE.read_text(encoding="utf-8")
data = json.loads(raw)
assert json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n" == raw
print("before:", json.dumps(data["prd"], ensure_ascii=False))
data["prd"] = {"id": "PRD-0001", "revision": revision, "hash": content_hash}
data["frozen_at"] = datetime.now().astimezone().replace(microsecond=0).isoformat()
BASE.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("after:", json.dumps(data["prd"], ensure_ascii=False), "frozen_at:", data["frozen_at"])
