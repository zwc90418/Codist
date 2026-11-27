"""Re-freeze the PRD contract baseline pin to the current PRD revision/hash."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
BASE = ROOT / "docs/prd-contract-baseline.json"
PRD = ROOT / "prd/PRD-0001.md"

text = PRD.read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-prd\r?\n(.*?)\r?\n```", text, re.S).group(1))
revision = block["revision"]
confirmation = block["confirmation"]
hash_value = confirmation.get("digest")
raw = BASE.read_text(encoding="utf-8")
data = json.loads(raw)
assert json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n" == raw, "unexpected style"
print("before:", json.dumps(data["prd"], ensure_ascii=False))
data["prd"] = {"id": "PRD-0001", "revision": revision, "hash": hash_value}
data["frozen_at"] = __import__("datetime").datetime.now().astimezone().replace(microsecond=0).isoformat()
BASE.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("after:", json.dumps(data["prd"], ensure_ascii=False), "frozen_at:", data["frozen_at"], "items:", len(data["items"]))
