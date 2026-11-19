"""``python -m codist`` / ``codist`` 统一入口（REQ-104 / AC-128）。

子命令表只做**转发**：每个子命令调用对应模块已有的 ``main(argv)``，不复制那套
argparse 参数；退出码原样透传。``init`` 是唯一由本模块解析的施工动作（骨架生成
在 :mod:`codist.bootstrap`，io 层不做参数解析）。

``codist --help`` 必须能发现 init / next / prd / claims / impact；未知子命令与
缺必需参数统一退出 2，与各模块入口的使用错误码一致。
"""

from __future__ import annotations

import argparse
import importlib
import sys
from typing import Sequence

from .entry_authority import FORWARD as FORWARD

#: AC-128 的 help 可发现性最小集合。
REQUIRED_HELP = ("init", "next", "prd", "claims", "impact")


def _call(module_name: str, argv: Sequence[str]) -> int:
    """调用子模块的 ``main``；``SystemExit`` 转成退出码，不吞掉。"""
    module = importlib.import_module(module_name)
    main = getattr(module, "main", None)
    if not callable(main):
        print(f"E_INTERNAL: {module_name} 没有 main(argv)", file=sys.stderr)
        return 3
    try:
        result = main(list(argv))
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return 0
        return code if isinstance(code, int) else 2
    return int(result or 0)


def _parser() -> argparse.ArgumentParser:
    """只用于渲染顶层 help；实际转发不经过这套子解析器。"""
    parser = argparse.ArgumentParser(
        prog="codist",
        description="施工链工具统一入口；与 python -m codist.<module> 同语义同退出码。",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init", help="在空目录生成项目骨架（幂等、不写账本）")
    init.add_argument("project", help="项目名，如 demo（用于 reqdiscuss/<项目>/）")
    for name, (_, help_text) in FORWARD.items():
        sub.add_parser(name, help=help_text)
    return parser


def _init_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codist init")
    parser.add_argument("project", help="项目名，如 demo（用于 reqdiscuss/<项目>/）")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    values = list(sys.argv[1:] if argv is None else argv)
    if not values:
        print(_parser().format_usage(), file=sys.stderr, end="")
        print("codist: error: 缺子命令（试 codist --help）", file=sys.stderr)
        return 2
    if values[0] in ("-h", "--help"):
        print(_parser().format_help(), end="")
        return 0

    command, rest = values[0], values[1:]
    if command == "init":
        try:
            args = _init_parser().parse_args(rest)
        except SystemExit as exc:
            code = exc.code
            if code is None:
                return 0
            return code if isinstance(code, int) else 2
        from .bootstrap import init_skeleton

        try:
            result = init_skeleton(".", args.project)
        except (OSError, ValueError) as exc:
            print(f"E_INPUT: {exc}", file=sys.stderr)
            return 2
        created = "已创建" if result["created"] else "已存在（未改动）"
        print(f"{created} {result['project']} 骨架：{', '.join(result['directories'])}")
        for item in result["files"]:
            state = "已创建" if item["created"] else "已存在（未改动）"
            print(f"  {item['path']}: {state}")
        return 0

    if command not in FORWARD:
        print(_parser().format_usage(), file=sys.stderr, end="")
        print(
            f"codist: error: 未知子命令 {command!r}；"
            f"可选：{', '.join(('init', *FORWARD))}",
            file=sys.stderr,
        )
        return 2

    return _call(FORWARD[command][0], rest)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
