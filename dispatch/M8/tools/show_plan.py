"""打印 docs/plan.milestones.json 的结构与 M7/M7B/M8/M9 条目（督导核对用）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PLAN = Path("docs/plan.milestones.json")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(PLAN.read_text(encoding="utf-8"))
    print("top keys:", list(data.keys()))
    print("schema:", data.get("schema"))
    print("prd:", json.dumps(data.get("prd"), ensure_ascii=False))
    print("arch:", json.dumps(data.get("arch"), ensure_ascii=False))
    print("scale_hint:", json.dumps(data.get("scale_hint"), ensure_ascii=False)[:200])
    for m in data["milestones"]:
        if m.get("id") in ("M7", "M7B", "M8", "M9"):
            print(f"\n--- {m['id']} keys={sorted(m)}")
            print(json.dumps(m, ensure_ascii=False, indent=1)[:1600])
    rm = data["requirement_milestone"]
    for ms in ("M8", "M9"):
        print(f"{ms}:", [k for k, v in rm.items() if v == ms])
    print("REQ 总数:", len(rm), "最大:", max(rm, key=lambda s: int(s.split('-')[1])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
