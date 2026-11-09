"""R1：把非 review 候选锚点改判 prd，并挂到 rev29 的 REQ。

只改 `reqdiscuss/codist/coverage.json`；#06（review 时序）与 #09（常量权威，延 M6）保持 out_of_scope。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATH = ROOT / "reqdiscuss" / "codist" / "coverage.json"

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
    anchors = data["anchors"]
    for suffix, target in TARGETS.items():
        key = f"codist/2026-11-09-review-reqs#{suffix}"
        entry = dict(anchors[key])
        entry["verdict"] = "prd"
        entry["target"] = target
        entry.pop("reason", None)
        anchors[key] = entry
    six = "codist/2026-11-09-review-reqs#06"
    anchors[six] = {
        "reason": "review 侧语义（评审必须早于注册），按 2026-11-09 裁定移 M6，不在 M5B 升版",
        "title": anchors[six]["title"],
        "verdict": "out_of_scope",
    }
    nine = "codist/2026-11-09-review-reqs#09"
    anchors[nine] = {
        "reason": "常量单一权威需要 ARCH 的 arch@4 常量登记表；rev29 不含它，归 M6",
        "title": anchors[nine]["title"],
        "verdict": "out_of_scope",
    }
    PATH.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print("updated", len(TARGETS), "anchors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
