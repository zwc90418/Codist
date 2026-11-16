"""Print a compact dry-run summary from dryrun-results.json."""
from __future__ import annotations

import json
import pathlib

data = json.loads(
    pathlib.Path("dispatch/DRW-0020-REV2/run/dryrun-results.json").read_text(encoding="utf-8")
)
print("at", data["at"])
print("real_ledger_unchanged", data["ledger"]["real_unchanged"])
print("real_ledger_before", data["ledger"]["before"]["real_ledger"])
print("real_ledger_after ", data["ledger"]["after"]["real_ledger"])
for name, rows in data["rows"].items():
    print(f"\n=== {name} ({len(rows)} steps) ===")
    for row in rows:
        output = row["output"].splitlines()
        key = ""
        for line in output:
            if any(token in line for token in ("ImportError", "No module named", "Ran ", "OK", "L0", "L1", "FAILED", "ERROR:")):
                key = line.strip()
        print(f"{row['task']}/{row['n']} intent={row['intent']} exit={row['exit']} expect={row['expect']} key={key[:160]}")
