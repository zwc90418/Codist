"""只读探针：对候选块跑 amend_findings，看差集门到底放不放行（不写 registry）。

用法：py -X utf8 dispatch/M8/tools/probe_amend.py <candidate.md> <repair|align|scope>
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import drawing  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402


def main() -> int:
    path, reason = sys.argv[1], sys.argv[2]
    block, parse = drawing.read_document(ROOT / path)
    if block is None or parse:
        print(json.dumps(parse, ensure_ascii=False, indent=2))
        return 2
    ledger = Ledger(ROOT)
    events = ledger.verified_events()
    outcome = drawing.amend_findings(
        block,
        reason=reason,
        of=block["revision"] - 1,
        root=ROOT,
        events=events,
        today=date(2026, 11, 24),
    )
    findings, record = outcome[0], outcome[1]
    blocking = [f for f in findings if str(f.get("severity", "error")).lower() in ("error", "block")]
    print(f"reason={reason} findings={len(findings)} blocking={len(blocking)} record={record}")
    for f in findings:
        print(" ", f.get("severity", "?"), f.get("code"), f.get("path"), str(f.get("message"))[:160])
    return 0 if not blocking else 1


if __name__ == "__main__":
    raise SystemExit(main())
