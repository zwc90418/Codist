"""``codist.findings``：P0–P3 评审债清单的薄命令面（REQ-18 / AC-26）。

本模块**只有参数与退出码**：清单读取、severity 闭集、核销与收口门都在
:mod:`codist.review_debt`。它不另写一套 P0–P3 规则，也不把“没有清单”当成
“已清账”。

命令面（图 EP-01 / W-01）::

    py -m codist.findings --severity p2 --open          # exit 0，只列未关闭的 p2
    py -m codist.findings --severity p9 --open          # exit 2，E_FIELD_OUT_OF_RANGE

``--severity`` 不在 p0…p3 闭集时**拒绝查询**，不退化成空清单或全量清单。
"""

from __future__ import annotations

import argparse
import sys

from . import review_debt


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m codist.findings",
        description="P0–P3 评审债清单（判定与清单都委托 codist.review_debt）",
    )
    parser.add_argument("--severity", required=True,
                        help="p0 / p1 / p2 / p3；闭集外拒绝（exit 2）")
    parser.add_argument("--open", action="store_true",
                        help="只列未关闭（status != closed）的条目")
    parser.add_argument("--root", default=".", help="项目根（缺省 .）")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if args.severity not in review_debt.SEVERITY_SET:
        print(
            f"E_FIELD_OUT_OF_RANGE: --severity {args.severity!r} 不在闭集 "
            f"{list(review_debt.SEVERITIES)}",
            file=sys.stderr,
        )
        return 2
    problems, _present = review_debt.p2_problems(args.root)
    if problems:
        for item in problems:
            print(f"{item['code']}: {item['path']}: {item['message']}",
                  file=sys.stderr)
        return 2
    rows = (
        review_debt.open_severity(args.root, args.severity)
        if args.open
        else review_debt.rows_by_severity(args.root, args.severity)
    )
    for row in rows:
        print(
            f"{row.get('id')}\t{row.get('severity')}\t{row.get('status')}\t"
            f"{row.get('owner')}\t{row.get('due')}\t{row.get('artifact')}"
        )
    print(f"{args.severity} 共 {len(rows)} 条"
          + ("（只含未关闭）" if args.open else ""))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
