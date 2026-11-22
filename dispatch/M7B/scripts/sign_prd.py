import json
from pathlib import Path

from codist.canonical import prd_digest, prd_hash
from codist.prd_parse import parse_document
from codist.prd_registration import _replace_machine_block

p = Path("prd/PRD-0001.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_document(text)
assert block and not findings, findings
digest = prd_digest(block["requirements"], block["acceptance"])
block["confirmation"] = {
    "by": "agent",
    "at": "2026-11-22T09:10:00+08:00",
    "authorization": "operator@2026-11-22T09:00+08:00:M7B-T0-A",
    "digest": digest,
}
p.write_text(_replace_machine_block(text, block), encoding="utf-8", newline="\n")
print("prd_hash", prd_hash(block), "digest", digest)

bp = Path("docs/prd-contract-baseline.json")
d = json.loads(bp.read_text(encoding="utf-8"))
d["frozen_at"] = "2026-11-22"
d["prd"] = {"id": "PRD-0001", "revision": 35, "hash": prd_hash(block)}
bp.write_text(
    json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
    encoding="utf-8",
    newline="\n",
)
print("baseline", d["prd"])
