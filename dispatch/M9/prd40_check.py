"""Print registered PRD revisions 39/40 (read-only sanity check)."""
import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
doc = json.load(io.open("prd/REGISTRY.json", encoding="utf-8"))
entries = doc["entries"]
for e in entries[-3:]:
    print(e.get("revision"), e.get("prd_hash"), e.get("seq"), (e.get("confirmation") or {}).get("capability_ref"))
