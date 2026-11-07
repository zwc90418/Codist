"""PRE-M6 / W3：逐个查出迁回基线的 8 项（只读）。

用法（仓库根，PYTHONPATH=src）：``py -3 dispatch/PRE-M6/tools/w3_query.py``
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WANT = [
    "cli:codist.__main__",
    "cli:codist.__main__#init",
    "cli:codist.next",
    "cli:codist.next#opt:--preflight",
    "cli:codist.next#opt:--json",
    "cli:codist.prd#confirm",
    "cli:codist.claims#opt:--reset",
    "cli:codist.impact#prd-candidates",
]


def main() -> int:
    data = json.loads(
        (ROOT / "docs" / "capability-baseline.json").read_text(encoding="utf-8")
    )
    items = {item["capability"]: item for item in data["items"]}
    print(f"frozen_at={data['frozen_at']} total={len(data['items'])} ratchet={data['ratchet']}")
    missing = 0
    for capability in WANT:
        item = items.get(capability)
        if item is None:
            missing += 1
            print(f"MISSING {capability}")
            continue
        fields = {key: item[key] for key in ("claimed_by", "due", "kind", "owner")}
        print(f"{capability} -> {fields}")
    print(f"found={len(WANT) - missing}/{len(WANT)}")
    return 0 if missing == 0 else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
