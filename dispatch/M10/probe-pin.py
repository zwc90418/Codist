"""只读诊断 3：为什么 DRW-0048 被认为没有钉在当前 (PRD, ARCH) 对上。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import alignment, arch_impact  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

events = list(Ledger(ROOT).verified_events())
decision = arch_impact.evaluate_state(ROOT, events)
state = decision["state"]
record = state.get("record") or {}
reg = arch_impact._registered_drawing_doc(ROOT, events, "DRW-0048")
out = {
    "record_schema": record.get("schema"),
    "pair": record.get("pair"),
    "registered_rev": (reg or {}).get("revision"),
    "registered_prd": ((reg or {}).get("prd")),
    "registered_arch": ((reg or {}).get("architecture") or {}).get("arch"),
    "pinned_at_head": alignment.pinned_at_head(reg, record.get("pair")),
    "reg_is_none": reg is None,
}
canon = {}
try:
    text = (ROOT / "drawings" / "DRW-0048.md").read_text(encoding="utf-8")
    import re as _re
    block = json.loads(_re.search(r"```codist-drawing\n(.*?)\n```", text, _re.S).group(1))
    canon = {"canonical_rev": block.get("revision"), "canonical_prd": block.get("prd"),
             "canonical_arch": (block.get("architecture") or {}).get("arch"),
             "canonical_pinned": alignment.pinned_at_head(block, record.get("pair"))}
except Exception as exc:  # noqa: BLE001
    canon = {"error": str(exc)}
out["canonical"] = canon
print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
