from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from codist.drawing import read_document
from codist.drawing_schema import drawing_hash

MD = ROOT / "drawings" / "DRW-0002.md"
text = MD.read_text(encoding="utf-8")
block, _ = read_document(str(MD))
t09 = next(t for t in block["tasks"] if t["task_id"] == "T09")
if "ledger_core#verify_chain" not in t09["declarations"]["authority_of"]:
    t09["declarations"]["authority_of"].append("ledger_core#verify_chain")
block.pop("confirmation", None)
digest = drawing_hash(block)
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-17T23:59:00+08:00",
    "capability_ref": "operator@2026-11-17T19:25+08:00:A1-continue-DRW-0002#milestone-override",
    "drawing_hash": digest,
}
start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
end = text.rindex("\n```")
MD.write_text(
    text[:start] + json.dumps(block, ensure_ascii=False, indent=2) + text[end:],
    encoding="utf-8",
    newline="\n",
)
print("digest", digest)
