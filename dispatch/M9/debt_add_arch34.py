"""追加 ARCH-0001 rev34 一条占位债（幂等）。

MILESTONES 的 rev 不是已注册制品（计划表只登记 PLAN 版本），`review_debt.check` 会判
`E_REVIEW_DEBT_UNKNOWN`，所以计划占位**不进**债务表——这是已知坑，不在这里复现。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEBT = ROOT / "reviews" / "REVIEW-DEBT.json"

ROW = {
    "artifact": {
        "hash": "4e52872e85b0e2cec0f5ed558eddd61a0578dc96e8cb9a4c3964424382a7438b",
        "id": "ARCH-0001",
        "kind": "arch",
        "rev": 34,
    },
    "status": "placeholder",
    "owner": "supervisor",
    "due": "2026-12-31",
    "target_milestone": "M9",
    "reason": (
        "ARCH rev34 纯钉版：PRD pin rev39→rev40（54fae0af…，REQ-172…181 / AC-198…207 过独立评审 r1–r4，"
        "P0/P1/P2 全 0）、confirmation 换版本号；components/layers/层间边/adrs/technology/build_buy/"
        "current_state/gaps/migrations/target_state 与 150 个模块逐字节相同，零删除——不命中四条 ARCH 禁区。"
        "占位文件 reviews/ARCH-0001.rev34.placeholder.json；独立复核并入 M9 收口前一次性 astra 批次。"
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
        table["updated_at"] = "2026-11-25T05:26:00+08:00"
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
