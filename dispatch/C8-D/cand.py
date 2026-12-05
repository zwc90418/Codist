import hashlib, json
from pathlib import Path
from codist import canonical, milestones
p = Path(r"F:\codist\docs\MILESTONES.draft.md")
raw = p.read_bytes()
block, _ = milestones.parse_document(raw.decode("utf-8"))
cands = {
    "canonical_bytes": hashlib.sha256(canonical.canonical_bytes(block)).hexdigest(),
    "json_sorted": hashlib.sha256(json.dumps(block, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
    "raw": hashlib.sha256(raw).hexdigest(),
}
for k, v in cands.items():
    print(k, v, v.startswith("e611279a"))
