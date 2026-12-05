"""Print full captured output for chosen dry-run rows."""
from __future__ import annotations

import json
import pathlib
import sys

data = json.loads(
    pathlib.Path("dispatch/DRW-0020-REV2/run/dryrun-results.json").read_text(encoding="utf-8")
)
wanted = set(sys.argv[1:])
for name, rows in data["rows"].items():
    for row in rows:
        key = f"{name}:{row['task']}/{row['n']}"
        if not wanted or key in wanted:
            print(f"\n===== {key} exit={row['exit']} cmd={row['cmd']} =====")
            print(row["output"])
