# -*- coding: utf-8 -*-
"""Build dispatch/DEBT-REVIEW-A/findings.json from the six review records."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REVIEWS = ROOT / "reviews"
OUT = ROOT / "dispatch" / "DEBT-REVIEW-A" / "findings.json"

ITEMS = [
    ("DRW-0001", 28),
    ("DRW-0002", 25),
    ("DRW-0003", 16),
    ("DRW-0004", 5),
    ("DRW-0011", 1),
    ("DRW-0012", 1),
]

SEV_LOW = {"P0": "p0", "P1": "p1", "P2": "p2", "P3": "p3"}


def main() -> None:
    items = []
    total = 0
    for drawing, rev in ITEMS:
        path = REVIEWS / f"{drawing}.rev{rev}.review.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        counts = {"p0": 0, "p1": 0, "p2": 0, "p3": 0}
        findings = []
        for finding in record["findings"]:
            severity = SEV_LOW[finding["severity"]]
            counts[severity] += 1
            findings.append({
                "severity": severity,
                "summary": finding["summary"],
                "path": finding["path"],
                "owner": "supervisor",
                "due": "2026-12-31",
            })
        total += len(findings)
        items.append({
            "drawing": drawing,
            "rev": rev,
            "review": f"reviews/{drawing}.rev{rev}.review.json",
            "counts": counts,
            "conclusion": record["conclusion"],
            "findings": findings,
        })
    document = {"schema": "codist/debt-sweep@1", "group": "A", "items": items}
    OUT.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"wrote {OUT} ({total} findings across {len(items)} drawings)")


if __name__ == "__main__":
    main()
