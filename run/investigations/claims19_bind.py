"""Fill the full binding (kind / text / full_digest / section_digest) for #19's five claims.

claims init only writes a skeleton (verdict + digest + anchor); the strict gate also compares
kind, text, full_digest and section_digest against the current splitter output.
"""
import json
from pathlib import Path

import sys

sys.path.insert(0, r"F:\codist\src")
from codist import anchor_claims  # noqa: E402

ROOT = Path(r"F:\codist")
DOC = ROOT / "reqdiscuss/codist/2026-11-23-m8-worker-review-channels.md"
CLAIMS = ROOT / "reqdiscuss/codist/claims.json"
PREFIX = "codist/2026-11-23-m8-worker-review-channels#19"

documents = anchor_claims.split(DOC.read_text(encoding="utf-8"))
doc_prefix = "codist/2026-11-23-m8-worker-review-channels"
mine = {f"{doc_prefix}{item['id']}": item for item in documents
        if str(item.get("anchor")) == "#19"}
print("splitter saw:", len(mine), sorted(mine)[:6])
data = json.loads(CLAIMS.read_text(encoding="utf-8"))
for claim_id, document in sorted(mine.items()):
    entry = data["claims"].get(claim_id)
    if entry is None:
        print("missing entry:", claim_id)
        continue
    for key in ("kind", "text", "full_digest", "section_digest", "digest"):
        if key in document:
            entry[key] = document[key]
    entry["anchor"] = f"{doc_prefix}{document['anchor']}"
    print(claim_id, "| kind:", entry.get("kind"), "| verdict:", entry.get("verdict"),
          "| text:", str(entry.get("text"))[:60])
CLAIMS.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("written", CLAIMS.stat().st_size)
