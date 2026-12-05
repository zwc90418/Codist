"""一次性补丁 7：内联任意模块级 helper（带栈防环）+ 常量字符串拼接的开关名。

``dsh_bridge._arguments(argv)`` 的参数没有默认值，且开关名是 ``"--" + option``，
两点都要覆盖，否则那棵命令树整棵缺席（codex r3 抽检同类）。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"

OLD_STATE = '''        self.returned: object = _UNKNOWN
        self.depth = 0
'''
NEW_STATE = '''        self.returned: object = _UNKNOWN
        self.stack: list[str] = []
        self.depth = 0
'''

OLD_VALUE = '''    def _value(self, node: ast.AST, env: dict[str, object]) -> object:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return env.get(node.id, _UNKNOWN)
        return _UNKNOWN
'''
NEW_VALUE = '''    def _value(self, node: ast.AST, env: dict[str, object]) -> object:
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.Name):
            return env.get(node.id, _UNKNOWN)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = self._value(node.left, env)
            right = self._value(node.right, env)
            if isinstance(left, str) and isinstance(right, str):
                return left + right
        return _UNKNOWN
'''

OLD_ARG = '''            for argument in node.args:
                if not (
                    isinstance(argument, ast.Constant)
                    and isinstance(argument.value, str)
                ):
                    continue
                if argument.value.startswith("-"):
                    target.flags.add(argument.value.split("=", 1)[0])
                    continue
                if argument.value not in ("command", "subcommand", "cmd", "action"):
                    continue
'''
NEW_ARG = '''            for argument in node.args:
                name = self._value(argument, env)
                if not isinstance(name, str):
                    continue
                if name.startswith("-"):
                    target.flags.add(name.split("=", 1)[0])
                    continue
                if name not in ("command", "subcommand", "cmd", "action"):
                    continue
'''

OLD_INLINE = '''        function = self.functions.get(name) if isinstance(func, ast.Name) else None
        if function is not None and len(function.args.defaults) >= len(
            function.args.args
        ):
            # 只内联“所有位置参数都有默认值”的 helper：``_arguments(argv=None)`` 也算。
            if self.depth >= 4:  # pragma: no cover - 防内联成环
                return _UNKNOWN
            saved = self.returned
            self.returned = _UNKNOWN
            self.depth += 1
            try:
                self._block(function.body, {})
                return self.returned
            finally:
                self.depth -= 1
                self.returned = saved
'''
NEW_INLINE = '''        function = self.functions.get(name) if isinstance(func, ast.Name) else None
        if function is not None and name not in self.stack and name != "main":
            # 内联模块级 helper（``parser = _parser()`` / ``args = _arguments(argv)``）；
            # 栈与深度上限防递归，参数不绑定（建 parser 不依赖它们）。
            if self.depth >= 6:  # pragma: no cover - 防内联成环
                return _UNKNOWN
            saved = self.returned
            self.returned = _UNKNOWN
            self.depth += 1
            self.stack.append(name)
            try:
                self._block(function.body, {})
                return self.returned
            finally:
                self.stack.pop()
                self.depth -= 1
                self.returned = saved
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in (
        (OLD_STATE, NEW_STATE),
        (OLD_VALUE, NEW_VALUE),
        (OLD_ARG, NEW_ARG),
        (OLD_INLINE, NEW_INLINE),
    ):
        assert source.count(old) == 1, f"锚点不唯一：{old[:40]}"
        source = source.replace(old, new)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")
    print("补丁 7 已应用：任意 helper 内联 + 常量拼接开关名")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
