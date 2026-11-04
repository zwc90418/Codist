"""``{python} -m codist.flow``：施工流程只读检查入口。

用法与退出码::

    {python} -m codist.flow check --dead-ends [--json]   # AC-10
    {python} -m codist.flow check --ladder   [--json]    # AC-12

- 退出 0：检查通过，没有任何问题。
- 退出 2：检查发现问题，或参数不合法（``E_USAGE``）。问题逐条输出
  ``<code>: <detail>``；带 ``--json`` 时写到 stdout 的 ``issues`` 里。

本命令**只读**：不读也不写账本、不写盘、不取墙钟；状态表与四档表全部来自
纯函数模块 :mod:`codist.flow_model`。``dispatch`` / ``note`` 子命令属于 B3，
本模块不为它们造占位实现。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Sequence

from . import flow_model

SCHEMA = "codist/flow-check@1"


class _Parser(argparse.ArgumentParser):
    """参数错误不打印 argparse 自带 usage，统一成 ``E_USAGE`` + 退出 2。"""

    def error(self, message: str) -> None:  # pragma: no cover - argparse 回调
        raise ValueError(message)


def check_dead_ends(*, model: Any = flow_model) -> tuple[Any, ...]:
    """AC-10 的判定：状态机没有死路；显式经过 ``states()`` 再喂给 ``dead_ends()``。"""
    states = tuple(model.states())
    return tuple(model.dead_ends(state_table=states))


def check_ladder(*, model: Any = flow_model) -> tuple[Any, ...]:
    """AC-12 的判定：显式走 ``ladder()`` / ``blocked_codes()`` 后复核四档。"""
    ladder = tuple(model.ladder())
    tiers = tuple(model.tiers())
    codes = tuple(model.blocked_codes())
    return tuple(model.ladder_issues(cases=ladder, tier_table=tiers, codes=codes))


def _issues_payload(issues: Sequence[Any]) -> list[dict[str, str]]:
    return [{"code": str(issue.code), "detail": str(issue.detail)} for issue in issues]


def _dead_ends_payload(issues: Sequence[Any]) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "check": "dead-ends",
        "ok": not issues,
        "issues": _issues_payload(issues),
    }


def _ladder_payload(issues: Sequence[Any], model: Any) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "check": "ladder",
        "ok": not issues,
        "issues": _issues_payload(issues),
        "tiers": [
            {
                "level": int(tier.level),
                "name": str(tier.name),
                "produces_blocked": bool(tier.produces_blocked),
            }
            for tier in model.tiers()
        ],
        "blocked_codes": sorted(str(code) for code in model.blocked_codes()),
        "task_blocked_codes": sorted(str(code) for code in model.TASK_BLOCKED_CODES),
    }


def _reconfigure(stream: Any) -> None:
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="{python} -m codist.flow",
        description="施工流程只读检查：状态机出口、失败四档与 blocked 码闭集。",
    )
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)
    check = commands.add_parser(
        "check",
        help="只读检查状态机出口（--dead-ends）或失败阶梯（--ladder）",
        description="只读检查；不读写账本，不写盘。",
    )
    group = check.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--dead-ends",
        action="store_true",
        dest="dead_ends",
        help="检查六个非终态各有合法出口（AC-10）",
    )
    group.add_argument(
        "--ladder",
        action="store_true",
        help="检查失败四档、8 个 blocked 码闭集与依赖门槛（AC-12）",
    )
    check.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    return parser


def main(argv: Sequence[str] | None = None, *, model: Any = flow_model) -> int:
    """CLI 入口；返回进程退出码（0 通过，2 问题或参数错误）。"""
    try:
        args = _parser().parse_args(argv)
    except ValueError as exc:
        print(f"E_USAGE: {exc}", file=sys.stderr)
        return 2

    _reconfigure(sys.stdout)
    _reconfigure(sys.stderr)

    if args.dead_ends:
        issues = check_dead_ends(model=model)
        payload = _dead_ends_payload(issues)
        total = len(tuple(model.states()))
        success = f"flow check --dead-ends: {total} 个状态，0 死路"
    else:
        issues = check_ladder(model=model)
        payload = _ladder_payload(issues, model)
        success = (
            f"flow check --ladder: {len(tuple(model.tiers()))} 档、"
            f"{len(tuple(model.blocked_codes()))} 个 blocked 码、依赖门槛一致"
        )

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        return 2 if issues else 0
    if issues:
        for issue in issues:
            print(f"{issue.code}: {issue.detail}", file=sys.stderr)
        print(f"flow: {len(issues)} 个问题", file=sys.stderr)
        return 2
    print(success)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
