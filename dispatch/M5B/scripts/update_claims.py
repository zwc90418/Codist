"""R1：claims 条款级同步 —— 把非 review 候选锚点下的条款改判 prd，并挂到 rev29 的 REQ。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATH = ROOT / "reqdiscuss" / "codist" / "claims.json"
PREFIX = "codist/2026-11-09-review-reqs#"

TARGETS = {
    "02": "REQ-115",
    "03": "REQ-117",
    "04": "REQ-118",
    "05": "REQ-119",
    "07": "REQ-120",
    "08": "REQ-121",
    "10": "REQ-120",
    "11": "REQ-122",
    "12": "REQ-123",
}


def main() -> int:
    data = json.loads(PATH.read_text(encoding="utf-8"))
    claims = data["claims"]
    changed = 0
    for key, item in list(claims.items()):
        anchor = item.get("anchor", "")
        if not anchor.startswith(PREFIX):
            continue
        suffix = anchor.split("#", 1)[1]
        if suffix in TARGETS:
            item["verdict"] = "prd"
            item["target"] = TARGETS[suffix]
            item.pop("reason", None)
            changed += 1
        elif suffix == "06":
            item["verdict"] = "out_of_scope"
            item["reason"] = "review 侧语义，按 2026-11-09 裁定移 M6"
            changed += 1
        elif suffix == "09":
            item["verdict"] = "out_of_scope"
            item["reason"] = "常量权威需要 arch@4 常量表；rev29 不含它，归 M6"
            changed += 1
    PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print("changed", changed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
