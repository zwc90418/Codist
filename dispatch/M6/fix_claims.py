"""用切分器的规范字段补齐新条款判定，避免制造新的 claims 形状债。"""

from __future__ import annotations

import json
import pathlib

from codist import claims_store

DISCUSS = pathlib.Path(r"F:\codist\reqdiscuss\codist")
DOCS = ["2026-11-11-m5c-drawing-contract.md", "2026-11-11-m6-review.md"]

coverage = json.loads((DISCUSS / "coverage.json").read_text(encoding="utf-8"))
claims = json.loads((DISCUSS / "claims.json").read_text(encoding="utf-8"))

canonical: dict[str, dict] = {}
for document in claims_store.document_claims(DISCUSS):
    if document["file"] in DOCS:
        canonical[document["id"]] = document

filled = 0
for claim_id, entry in claims["claims"].items():
    source = canonical.get(claim_id)
    if source is None:
        continue
    anchor = entry["anchor"]
    target = coverage["anchors"][anchor]
    merged = {key: value for key, value in source.items() if key not in ("id", "anchor", "file")}
    merged["anchor"] = anchor
    merged["verdict"] = target["verdict"]
    merged["note"] = target.get("title")
    if target["verdict"] == "prd":
        merged["target"] = target["target"]
    else:
        merged["reason"] = target["reason"]
    claims["claims"][claim_id] = merged
    filled += 1

claims_store.save(DISCUSS / "claims.json", claims)
print("filled", filled, "of", len(canonical))
