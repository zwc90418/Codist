"""只读探针：打印 PRD rev33 里本图 scope 的 REQ/AC 细节，供 F1/F2 与 @7 用例覆盖核对。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402

REQ_IDS = {"REQ-32", "REQ-102", "REQ-103", "REQ-104", "REQ-105", "REQ-106", "REQ-107"}
AC_IDS = {"AC-49", "AC-126", "AC-127", "AC-128", "AC-129", "AC-130", "AC-131"}


def main() -> int:
    prd = json.loads((ROOT / "prd" / "PRD-0001.rev33.json").read_text(encoding="utf-8"))
    machine = prd["machine"]
    print("revision", prd["revision"], "digest", prd.get("digest"))
    print("prd_hash", prd.get("prd_hash"))
    for req in machine.get("requirements", []):
        if req.get("req_id") in REQ_IDS:
            print(json.dumps(req, ensure_ascii=False, indent=2))
    for ac in machine.get("acceptance", []):
        if ac.get("ac_id") in AC_IDS:
            print(json.dumps(ac, ensure_ascii=False, indent=2))
    block, _ = read_document(ROOT / "drawings" / "DRW-0015.md")
    print("drawing keys", sorted(block))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
