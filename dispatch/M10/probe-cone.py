"""只读诊断 2：冲击锥明细 + 三张受影响图纸的当前状态。"""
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
cone = record.get("cone") or {}

summary = {
    "cone_status": cone.get("status"),
    "cone_ledger_seq": cone.get("ledger_seq"),
    "first_order": {k: cone.get("first_order", {}).get(k) for k in ("drawings", "tasks", "reqs", "acs", "modules", "components")},
    "second_order": {k: cone.get("second_order", {}).get(k) for k in ("drawings", "tasks", "reqs", "acs", "modules", "components")},
    "inputs": cone.get("inputs"),
    "three_defenses_keys": sorted((cone.get("three_defenses") or {}).keys()) if isinstance(cone.get("three_defenses"), dict) else None,
}

latest, pinned, revs = arch_impact._cone_drawing_docs(ROOT, events, state)
drawings: dict[str, object] = {}
for did in sorted({d for sec in ("first_order", "second_order") for d in (cone.get(sec, {}).get("drawings") or [])}):
    doc = latest.get(did)
    drawings[did] = {
        "latest_registered": (doc or {}).get("revision"),
        "pinned_rev": (pinned.get(did) or {}).get("revision"),
        "tasks": [t.get("task_id") for t in ((doc or {}).get("tasks") or [])],
        "align_tasks": [t.get("task_id") for t in ((doc or {}).get("tasks") or []) if t.get("kind") == "align"],
        "modules": sorted(alignment._doc_modules(doc) or ()),
        "prd_rev": ((doc or {}).get("prd") or {}).get("rev"),
        "accepted_tasks_after_cone": sorted(
            f"{did}/{e['payload']['task_id']}:{e['seq']}"
            for e in events
            if e.get("type") == "task.accepted" and isinstance(e.get("payload"), dict)
            and e["payload"].get("drawing_id") == did and (e.get("seq") or 0) > (cone.get("ledger_seq") or 0)
        ),
    }
summary["drawings"] = drawings
pend = alignment.pending(cone, events, latest, pinned_drawings=pinned, drawing_revs=revs)
summary["pending"] = pend
print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
