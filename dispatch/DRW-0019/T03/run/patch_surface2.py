"""一次性补丁 2：``for x in SOME.items()`` 的常量字典展开（统一入口的命令树）。

``codist.__main__`` 的 ``_parser()`` 里用 ``for name, (_, help_text) in FORWARD.items()``
注册全部子命令；不展开它，``{python} -m codist prd check`` 会被误判成漂移。
"""

from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parents[4] / "src" / "codist" / "doctor.py"

OLD = '''        if (
            isinstance(node, ast.Attribute)
            and node.attr == "items"
            and isinstance(node.value, ast.Name)
        ):
            literal = self.constants.get(node.value.id)
'''
NEW = '''        owner = None
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "items"
        ):
            owner = node.func.value
        elif isinstance(node, ast.Attribute) and node.attr == "items":
            owner = node.value
        if isinstance(owner, ast.Name):
            literal = self.constants.get(owner.id)
'''


def main() -> int:
    source = TARGET.read_text(encoding="utf-8")
    assert source.count(OLD) == 1, "锚点不唯一"
    TARGET.write_text(source.replace(OLD, NEW), encoding="utf-8", newline="\n")
    print("doctor.py 已补丁：SOME.items() 常量字典展开")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
