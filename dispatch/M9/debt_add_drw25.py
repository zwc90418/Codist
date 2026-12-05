"""追加 DRW-0025 rev1 一条占位债（幂等）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEBT = ROOT / "reviews" / "REVIEW-DEBT.json"

ROW = {
    "artifact": {
        "hash": "bfc7db209fc36478d7e8e136bdd4e8b0029a6bc5687476da0d23b45e02897c3e",
        "id": "DRW-0025",
        "kind": "drawing",
        "rev": 1,
    },
    "status": "placeholder",
    "owner": "supervisor",
    "due": "2026-12-31",
    "target_milestone": "M9",
    "reason": (
        "M9a 图纸 rev1（机器督导运行时地基 6 任务）以占位注册：已按 PRD rev40 的 AC-198/199/200/202 共 19 个 case "
        "逐条对齐、过独立干跑（4 条缺口全部处置，见 dispatch/DRW-0025/dry-run.md）。占位文件 "
        "reviews/DRW-0025.rev1.placeholder.json；图纸正式评审并入 M9 收口前一次性 astra 批次。"
    ),
}


def main() -> int:
    table = json.loads(DEBT.read_text(encoding="utf-8"))
    items = table["items"]
    key = (ROW["artifact"]["kind"], ROW["artifact"]["id"], ROW["artifact"]["rev"])
    have = {(i["artifact"].get("kind"), i["artifact"].get("id"), i["artifact"].get("rev")) for i in items}
    if key in have:
        print("已存在，跳过")
    else:
        items.append(ROW)
        table["updated_at"] = "2026-11-25T07:14:00+08:00"
        DEBT.write_text(
            json.dumps(table, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"债务表 {len(items)} 条（新增 1）")
    sys.path.insert(0, str(ROOT / "src"))
    from codist import review_debt  # noqa: PLC0415

    print("checks:", review_debt.check(ROOT))
    print("outstanding:", [(r["artifact"]["id"], r["artifact"]["rev"]) for r in review_debt.outstanding(ROOT)])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
