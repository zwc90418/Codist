"""列出每个 src 模块还能长多少行（≤400 的按 400 算；有棘轮行的按棘轮/批准上限算）。"""

import json
from pathlib import Path

LIMIT = 400
ratchet = json.loads(Path("arch/ratchet.json").read_text(encoding="utf-8"))
rows = []
for path in sorted(Path("src/codist").glob("*.py")):
    key = path.as_posix()
    actual = len(path.read_text(encoding="utf-8").splitlines())
    row = ratchet.get(key)
    if row is None:
        ceiling = LIMIT
        kind = "unratcheted"
    else:
        ceiling = max(row["lines"], (row.get("approval") or {}).get("lines", 0))
        kind = "ratchet"
    rows.append((ceiling - actual, key, actual, ceiling, kind))
for slack, key, actual, ceiling, kind in sorted(rows):
    flag = "  <-- 无余量" if slack <= 0 else ""
    print(f"{slack:5d} {key:40s} now={actual:4d} cap={ceiling:4d} {kind}{flag}")
