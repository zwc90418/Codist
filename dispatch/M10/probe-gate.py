"""只读：任一 (drawing, task) 的影响面派工门判定。

    py -X utf8 dispatch/M10/probe-gate.py DRW-0048 T04
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_impact  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

drawing = sys.argv[1] if len(sys.argv) > 1 else "DRW-0048"
task = sys.argv[2] if len(sys.argv) > 2 else "T04"
events = list(Ledger(ROOT).verified_events())
try:
    verdict = arch_impact.point_verdict(ROOT, "dispatch_request", events=events, drawing_id=drawing, task=task)
except Exception as exc:  # noqa: BLE001 - 诊断脚本，异常即结论
    print(json.dumps({"error": type(exc).__name__, "detail": str(exc)[:500]}, ensure_ascii=False, indent=2))
    raise SystemExit(2)
keep = {key: verdict.get(key) for key in ("hold", "gate", "level", "findings", "problems", "reason")}
print(json.dumps({"drawing": drawing, "task": task, **keep}, ensure_ascii=False, indent=2, default=str))
