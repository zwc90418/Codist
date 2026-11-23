"""rev5: patch drawing-block.json directly (T06 event name + modified list + revision bump)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"F:\codist")
BLOCK = ROOT / "dispatch" / "M8" / "M8A" / "drawing-block.json"

NEW_MODIFIED = [
    ("src/codist/flow_model.py", "T06: task.skipped event shape gains optional resume_after (REQ-165)"),
    ("src/codist/ledger_shapes.py", "T06: task.skipped resume_after enters ledger shape check (read-compat)"),
    ("src/codist/ledger_core.py", "T06: event closed set allows task.skipped with resume_after"),
    ("src/codist/ledger_view.py", "T06: L2 derives resume hint from accepted facts"),
]


def main() -> int:
    block = json.loads(BLOCK.read_text(encoding="utf-8"))
    block["revision"] = 5
    block["confirmation"]["at"] = "2026-11-23T17:05:00+08:00"
    for task in block["tasks"]:
        if task["task_id"] != "T06":
            continue
        decl = task["declarations"]
        decl["modified"] = [{"path": p, "fields": [], "reason": r} for p, r in NEW_MODIFIED]
        for d in task["deliverables"]:
            if d.get("name") == "src/codist/flow_model.py":
                d["shape"] = ("Reuse existing task.skipped (kind=deferred); add optional resume_after "
                              "(same-drawing task id) to its shape table; old records stay read-compatible")
    # hash must be recomputed by the builder; recompute here the same way
    import sys
    sys.path.insert(0, str(ROOT / "src"))
    from codist import declarations as decl_mod

    block.pop("confirmation", None)
    digest = decl_mod.drawing_hash(block)
    block["confirmation"] = {
        "by": "supervisor",
        "at": "2026-11-23T17:05:00+08:00",
        "capability_ref": "operator@2026-11-23T01:45+08:00:M8-NIGHT-AUTOSIGN",
        "drawing_hash": digest,
    }
    BLOCK.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"rev5 block hash={digest[:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
