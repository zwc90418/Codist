"""汇总 6 份评审记录 → dispatch/DEBT-REVIEW-B/findings.json（codist/debt-sweep@1）。"""

from __future__ import annotations

import json
from pathlib import Path

ITEMS = [
    ("DRW-0013", 1),
    ("DRW-0014", 1),
    ("DRW-0015", 2),
    ("DRW-0016", 4),
    ("DRW-0018", 3),
    ("DRW-0019", 4),
]

items = []
for did, rev in ITEMS:
    record = json.loads(Path(f"reviews/{did}.rev{rev}.review.json").read_text(encoding="utf-8"))
    counts = {"p0": 0, "p1": 0, "p2": 0, "p3": 0}
    findings = []
    for finding in record["findings"]:
        counts[finding["severity"].lower()] += 1
        findings.append(
            {
                "severity": finding["severity"].lower(),
                "summary": finding["summary"],
                "path": finding["path"],
                "owner": "supervisor",
                "due": "2026-12-31",
            }
        )
    counts = dict(sorted(counts.items()))
    items.append(
        {
            "drawing": did,
            "rev": rev,
            "review": f"reviews/{did}.rev{rev}.review.json",
            "counts": counts,
            "conclusion": record["conclusion"],
            "findings": findings,
        }
    )

document = {"schema": "codist/debt-sweep@1", "group": "B", "items": items}
Path("dispatch/DEBT-REVIEW-B/findings.json").write_text(
    json.dumps(document, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
    newline="\n",
)
total = sum(len(item["findings"]) for item in items)
print("items", len(items), "findings", total)
for item in items:
    print(item["drawing"], item["counts"], item["conclusion"], len(item["findings"]))
