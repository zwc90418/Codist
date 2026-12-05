"""只读诊断：DRW-0048/T01 的 dispatch_request 影响面判定为什么被 hold。

不改任何文件；只读账本与 arch/impacts/。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import alignment, arch_impact, impact_points  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

events = list(Ledger(ROOT).verified_events())
verdict = arch_impact.point_verdict(ROOT, "dispatch_request", events=events, drawing_id="DRW-0048", task="T01")
decision = arch_impact.evaluate_state(ROOT, events)
state = decision["state"]
record = state.get("record") or {}
cone = record.get("cone") or {}
out: dict[str, object] = {
    "hold": verdict.get("hold"),
    "gate": verdict.get("gate"),
    "level": verdict.get("level"),
    "record_schema": record.get("schema"),
    "record_pair": record.get("pair"),
    "cone_status": cone.get("status"),
    "affected": record.get("affected"),
    "channels": decision.get("channels"),
    "state_keys": sorted(state.keys()),
    "problems": state.get("problems") or state.get("findings"),
}
if isinstance(cone, dict) and cone.get("status") == "complete":
    latest, pinned, revs = arch_impact._cone_drawing_docs(ROOT, events, state)
    pend = alignment.pending(cone, events, latest, pinned_drawings=pinned, drawing_revs=revs)
    out["pending"] = pend
print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
