"""ARCH rev33 的占位 + 评审债登记（形状照抄 rev32 那条）。

用法：
    $env:PYTHONPATH="F:\\codist\\src"; py -X utf8 dispatch/M9/d3_arch33_review_debt.py --at 2026-11-25T02:42:00+08:00
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_schema, review_placeholder  # noqa: E402

ARCH = ROOT / "arch" / "ARCH-0001.md"
DEBT = ROOT / "reviews" / "REVIEW-DEBT.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--at", default="2026-11-25T02:42:00+08:00")
    args = parser.parse_args(argv)

    block, findings = arch_schema.parse(ARCH.read_text(encoding="utf-8"))
    if block is None or findings:
        print(f"ARCH 机器块不可用：{findings}")
        return 2
    revision = block["revision"]
    digest = review_placeholder.artifact_hash("arch", block)
    data = review_placeholder.make_placeholder(
        "arch", "ARCH-0001", revision, digest,
        reason=(
            "rev33 钉 PRD rev39 并登记 supervisor 组件 + 12 个 planned 模块，零删层/零删边/零 ADR 改动/"
            "零 technology 增删（不命中四条 ARCH 禁区）；另把 supervisor.handover 登记进事件闭集。"
            "独立复核并入 M9 收口前一次性 astra 批次。"
        ),
        target_milestone="M9",
        created_by="supervisor",
        at=args.at,
    )
    path = review_placeholder.write_placeholder(ROOT, data)
    print(f"placeholder {path} rev={revision} arch_hash={digest}")
    print(f"validate={review_placeholder.validate_placeholder(data)}")

    table = json.loads(DEBT.read_text(encoding="utf-8"))
    items = table["items"]
    if any(i["artifact"].get("id") == "ARCH-0001" and i["artifact"].get("rev") == revision
           for i in items):
        print("债务表已有该版本条目，跳过")
        return 0
    items.append({
        "artifact": {"kind": "arch", "id": "ARCH-0001", "rev": revision, "hash": digest},
        "status": "placeholder",
        "owner": "supervisor",
        "due": "2026-12-31",
        "target_milestone": "M9",
        "reason": (
            f"rev33 占位注册：只钉 PRD rev39、新增 supervisor 组件与 12 个 planned 模块、"
            f"target_state 增 M9 行、事件闭集加 supervisor.handover；层/边/ADR/technology 零改动，"
            f"证据见 dispatch/M9/ARCH33/。独立复核并入 M9 收口前一次性 astra 批次后销账。"
            f"占位文件 reviews/ARCH-0001.rev{revision}.placeholder.json。"
        ),
    })
    table["updated_at"] = args.at
    DEBT.write_text(
        json.dumps(table, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8", newline="\n",
    )
    print(f"债务表 {len(items)} 条（新增 ARCH rev{revision}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

