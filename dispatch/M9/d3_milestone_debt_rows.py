"""补记 MILESTONES rev28 / rev29 两条占位债（此前漏登记，`E_REVIEW_DEBT_UNKNOWN` 要求制品已注册）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

DEBT = ROOT / "reviews" / "REVIEW-DEBT.json"

ROWS = [
    {
        "artifact": {"kind": "milestones", "id": "MILESTONES", "rev": 28},
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-31",
        "target_milestone": "M9",
        "reason": (
            "计划 rev28 占位重确认：只把 plan.milestones.json 的 arch pin 从 rev29 同步到 rev32、"
            "补一条 rev38 之后的 milestones.confirmed，M9 行不改。占位文件 "
            "reviews/MILESTONES.rev28.placeholder.json；独立复核并入 M9 收口前一次性 astra 批次。"
        ),
    },
    {
        "artifact": {"kind": "milestones", "id": "MILESTONES", "rev": 29},
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-31",
        "target_milestone": "M9",
        "reason": (
            "计划 rev29 占位重确认：prd pin 38→39、arch pin 32→33，M9 行细化（title/to_state/"
            "req_refs 补到 15 条，含 REQ-172…REQ-181），M1–M8 行未动。占位文件 "
            "reviews/MILESTONES.rev29.placeholder.json；独立复核并入 M9 收口前一次性 astra 批次。"
        ),
    },
]


def main() -> int:
    table = json.loads(DEBT.read_text(encoding="utf-8"))
    items = table["items"]
    have = {(i["artifact"].get("kind"), i["artifact"].get("id"), i["artifact"].get("rev"))
            for i in items}
    added = 0
    for row in ROWS:
        key = (row["artifact"]["kind"], row["artifact"]["id"], row["artifact"]["rev"])
        if key in have:
            continue
        placeholder = ROOT / "reviews" / f"MILESTONES.rev{row['artifact']['rev']}.placeholder.json"
        data = json.loads(placeholder.read_text(encoding="utf-8"))
        row["artifact"]["hash"] = data["artifact"]["hash"]
        items.append(row)
        added += 1
    table["updated_at"] = "2026-11-25T02:53:00+08:00"
    DEBT.write_text(json.dumps(table, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                    encoding="utf-8", newline="\n")
    print(f"债务表 {len(items)} 条（新增 {added}）")
    sys.path.insert(0, str(ROOT / "src"))
    from codist import review_debt  # noqa: PLC0415

    print("outstanding:", [r["artifact"]["id"] for r in review_debt.outstanding(ROOT)])
    print("checks:", review_debt.check(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
