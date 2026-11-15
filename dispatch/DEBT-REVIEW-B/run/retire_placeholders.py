"""同名 rev 占位退役：只删与本次评审同 rev 的 placeholder；先断言再删。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path("F:/codist")
ITEMS = [
    ("DRW-0013", 1),
    ("DRW-0014", 1),
    ("DRW-0015", 2),
    ("DRW-0016", 4),
    ("DRW-0018", 3),
    ("DRW-0019", 4),
]

deleted = []
kept = []
for did, rev in ITEMS:
    review = REPO / "reviews" / f"{did}.rev{rev}.review.json"
    assert review.is_file(), review
    placeholder = REPO / "reviews" / f"{did}.rev{rev}.placeholder.json"
    if not placeholder.exists():
        continue
    payload = json.loads(placeholder.read_text(encoding="utf-8"))
    assert payload.get("schema") == "codist/placeholder@1", placeholder
    artifact = payload.get("artifact") or {}
    assert artifact.get("kind") == "drawing", placeholder
    assert artifact.get("id") == did, placeholder
    assert artifact.get("rev") == rev, (placeholder, artifact.get("rev"))
    digest = hashlib.sha256(placeholder.read_bytes()).hexdigest()
    resolved = placeholder.resolve()
    assert resolved.parent == (REPO / "reviews").resolve(), resolved
    placeholder.unlink()
    deleted.append({"path": f"reviews/{placeholder.name}", "sha256": digest, "rev": rev})

for candidate in sorted((REPO / "reviews").glob("*.placeholder.json")):
    name = candidate.name
    if any(name == Path(item["path"]).name for item in deleted):
        continue
    kept.append(f"reviews/{name}")

print(json.dumps({"deleted": deleted, "kept_count": len(kept), "kept": kept}, ensure_ascii=False, indent=2))
