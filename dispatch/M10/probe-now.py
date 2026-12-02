"""只读诊断 4：注入时钟后重跑 dispatch_request 判定，并直接算 dispatch_conflicts。"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import alignment, arch_impact, impact_points  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

NOW = datetime.now().astimezone().isoformat(timespec="seconds")
events = list(Ledger(ROOT).verified_events())
verdict = arch_impact.point_verdict(ROOT, "dispatch_request", events=events, drawing_id="DRW-0048", task="T01", now=NOW)
decision = arch_impact.evaluate_state(ROOT, events, now=NOW)
state = decision["state"]
record = state.get("record") or {}
cone = record.get("cone") or {}
reg = arch_impact._registered_drawing_doc(ROOT, events, "DRW-0048")
mods = sorted(alignment._doc_modules(reg) or ())
latest, pinned, revs = arch_impact._cone_drawing_docs(ROOT, events, state)
pend = alignment.pending(cone, events, latest, pinned_drawings=pinned, drawing_revs=revs)
pol = alignment.dispatch_conflicts(pend, drawing_id="DRW-0048", task="T01", modules=mods, pin_block=reg, head_pair=record.get("pair"))
out = {
    "now": NOW,
    "hold": verdict.get("hold"),
    "gate": verdict.get("gate"),
    "level": verdict.get("level"),
    "grant_findings": decision.get("grant_findings"),
    "grants": decision.get("grants"),
    "channels": [(c.get("id"), c.get("available")) for c in decision.get("channels") or ()],
    "drawing_modules": mods,
    "pending_modules": pend.get("modules"),
    "pending_drawings_count": len(pend.get("drawings") or ()),
    "dispatch_conflicts_with_pin": pol,
    "dispatch_conflicts_no_pin": alignment.dispatch_conflicts(pend, drawing_id="DRW-0048", task="T01", modules=mods),
}
print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
