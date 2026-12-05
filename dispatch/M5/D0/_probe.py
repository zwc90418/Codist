"""D0 baseline probe: read PRD block, compute hash, candidates, produced."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.canonical import prd_digest, prd_hash  # noqa: E402
from codist.prd_parse import parse_document  # noqa: E402
from codist.prd_duplicates import atomicity_candidates  # noqa: E402
from codist.drawing_parse import parse_document as parse_drawing  # noqa: E402
from codist.evaluate import _produced  # noqa: E402

text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
block, findings = parse_document(text)
assert block is not None, findings
print("revision:", block.get("revision"))
print("req_count:", len(block.get("requirements") or []))
print("ac_count:", len(block.get("acceptance") or []))
print("prd_hash:", prd_hash(block))
print("confirmation:", json.dumps(block.get("confirmation"), ensure_ascii=False)[:400])
print("digest:", prd_digest(block.get("requirements"), block.get("acceptance")))

cands = atomicity_candidates(block["requirements"])
print("candidate_count:", len(cands))
print("CANDIDATES:", json.dumps(cands, ensure_ascii=False, indent=1))

drawings = []
for path in sorted((ROOT / "drawings").glob("DRW-*.md")):
    dblock, dfind = parse_drawing(path.read_text(encoding="utf-8"))
    assert dblock is not None, (path, dfind)
    drawings.append(dblock)
print("drawing_count:", len(drawings))
produced = _produced(drawings)
print("produced_count:", len(produced))
print("PRODUCED:", json.dumps(sorted(produced), ensure_ascii=False))

print("REQ-102..107:")
for req in block["requirements"]:
    if req.get("req_id") in {f"REQ-{i}" for i in range(102, 108)}:
        print(json.dumps(req, ensure_ascii=False, indent=1))
