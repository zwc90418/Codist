"""一次性补丁：doctor 的命令树两处补全（参数组、未知调用的接收者/实参）。

只跑一次；跑完本文件留在 run/ 里作为“改了什么”的记录。
"""

from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parents[4] / "src" / "codist" / "doctor.py"

OLD_GROUP = '''        if name == "add_subparsers":
            return _SubParsers(self._as_node(self._expr(func.value, env)))
'''
NEW_GROUP = '''        if name in ("add_subparsers", "add_mutually_exclusive_group", "add_argument_group"):
            # 子命令容器与参数组都挂在同一个父解析器上：组里的开关属于父节点。
            return _SubParsers(self._as_node(self._expr(func.value, env)))
'''

OLD_TAIL = '''        if isinstance(func, ast.Attribute):
            # 接收者也要建出来：``_parser().parse_args`` 里的 ``_parser()`` 不能漏。
            self._expr(func.value, env)
        return _UNKNOWN
'''
NEW_TAIL = '''        # 未知调用也把接收者与实参走一遍：``print(_parser().format_help())`` 里的
        # ``_parser()`` 不能漏（否则 __main__ 的命令树是空的）。
        if isinstance(func, ast.Attribute):
            self._expr(func.value, env)
        for argument in node.args:
            self._expr(argument, env)
        for keyword in node.keywords:
            self._expr(keyword.value, env)
        return _UNKNOWN
'''


def main() -> int:
    source = TARGET.read_text(encoding="utf-8")
    assert source.count(OLD_GROUP) == 1, "参数组补丁的锚点不唯一"
    assert source.count(OLD_TAIL) == 1, "未知调用补丁的锚点不唯一"
    patched = source.replace(OLD_GROUP, NEW_GROUP).replace(OLD_TAIL, NEW_TAIL)
    TARGET.write_text(patched, encoding="utf-8", newline="\n")
    print("doctor.py 已补丁：参数组 + 未知调用的接收者/实参")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
