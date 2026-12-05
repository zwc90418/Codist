"""列出棘轮基线与当前行数的余量（负数=已超基线）。"""

import json
from pathlib import Path

data = json.loads(Path("arch/ratchet.json").read_text(encoding="utf-8"))
rows = []
for path, row in data.items():
    p = Path(path)
    if not p.exists():
        rows.append((path, row["lines"], None, None))
        continue
    actual = len(p.read_text(encoding="utf-8").splitlines())
    slack = row["lines"] - actual
    approval = row.get("approval", {}).get("lines")
    rows.append((path, row["lines"], actual, slack, approval))
rows.sort(key=lambda r: (r[3] is None, r[3] if r[3] is not None else 0))
for r in rows:
    print(f"{r[0]:48s} base={r[1]:5d} now={str(r[2]):>5s} slack={str(r[3]):>6s} approval={r[4]}")
