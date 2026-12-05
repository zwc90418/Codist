"""一次性补丁 8（r4）：开关带参数个数（arity）+ BooleanOptionalAction 反向开关 + --help。

r4 的两条 P1 都出在“把开关当无参”的假设上：

- ``drawing`` 的 ``--strict`` 是 ``BooleanOptionalAction``，真实 parser 同时接受
  ``--no-strict``；``--help`` 是 argparse 自动加的，任何一层都有。
- ``sources --root check frobnicate``：真实 parser 把 ``check`` 当 ``--root`` 的值，
  再因子命令 ``frobnicate`` 非法退 2。按“下一个词是不是子命令”猜参数个数会漏判。

修法：命令树里把开关记成 ``flag -> 需要吃掉的参数个数``，解析时按真实个数消费。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD_NODE = '''    __slots__ = ("name", "children", "flags", "is_root")

    def __init__(self, name: str) -> None:
        self.name = name
        self.children: dict[str, "_CommandNode"] = {}
        self.flags: set[str] = set()
        self.is_root = False
'''
NEW_NODE = '''    __slots__ = ("name", "children", "flags", "is_root")

    def __init__(self, name: str) -> None:
        self.name = name
        self.children: dict[str, "_CommandNode"] = {}
        #: 开关 → 它要吃掉几个参数（0 = 布尔开关）。``--help`` 由 argparse 自动加，
        #: 判定时一律允许，不必在这里登记。
        self.flags: dict[str, int] = {}
        self.is_root = False
'''

OLD_ARG = '''            for argument in node.args:
                name = self._value(argument, env)
                if not isinstance(name, str):
                    continue
                if name.startswith("-"):
                    target.flags.add(name.split("=", 1)[0])
                    continue
                if name not in ("command", "subcommand", "cmd", "action"):
                    continue
'''
NEW_ARG = '''            action = self._action_name(node.keywords)
            arity = self._arity(action, self._nargs(node.keywords))
            for argument in node.args:
                name = self._value(argument, env)
                if not isinstance(name, str):
                    continue
                if name.startswith("-"):
                    flag = name.split("=", 1)[0]
                    target.flags[flag] = arity
                    if action == "BooleanOptionalAction" and flag.startswith("--"):
                        target.flags[f"--no-{flag[2:]}"] = arity
                    continue
                if name not in ("command", "subcommand", "cmd", "action"):
                    continue
'''

OLD_HELPERS = '''    @staticmethod
    def _as_node(value: object) -> "_CommandNode | None":
'''
NEW_HELPERS = '''    @staticmethod
    def _action_name(keywords: list[ast.keyword]) -> str | None:
        for keyword in keywords:
            if keyword.arg != "action":
                continue
            value = keyword.value
            if isinstance(value, ast.Attribute):
                return value.attr
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                return value.value
        return None

    @staticmethod
    def _nargs(keywords: list[ast.keyword]) -> object:
        for keyword in keywords:
            if keyword.arg != "nargs":
                continue
            value = keyword.value
            if isinstance(value, ast.Constant):
                return value.value
        return None

    @staticmethod
    def _arity(action: str | None, nargs: object) -> int:
        """该开关吃几个参数；与 argparse 的常见 action/nargs 对齐。"""
        if action in {
            "store_true", "store_false", "store_const", "count",
            "append_const", "help", "version", "BooleanOptionalAction",
        }:
            return 0
        if nargs == 0 or nargs == "?":
            return 0
        if isinstance(nargs, int):
            return nargs
        if isinstance(nargs, str) and nargs in {"*", "+", "REMAINDER", "..."}:
            return 0
        return 1

    @staticmethod
    def _as_node(value: object) -> "_CommandNode | None":
'''

OLD_PARSE = '''            path: list[str] = []
            flags: list[str] = []
            path_closed = False
            index = 0
            while index < len(tokens):
                token = tokens[index]
                index += 1
                if token.startswith("--"):
                    flags.append(token.split("=", 1)[0])
                    # 开关的参数值不是子命令：下一个 token 不是当前层的子命令就跳过它。
                    if index < len(tokens):
                        nxt = tokens[index]
                        if (
                            not nxt.startswith("-")
                            and node is not None
                            and nxt not in node.children
                        ):
                            index += 1
                    continue
                if token.startswith("-"):
                    continue
                if path_closed:
                    continue
                if node is not None and node.children:
                    child = node.children.get(token)
                    path.append(token)
                    node = child  # 未知的一段也记下来，交给漂移核对报
                    continue
                if node is None and not path and not flags:
                    path.append(token)
                path_closed = True
'''
NEW_PARSE = '''            path: list[str] = []
            flags: list[str] = []
            allowed: dict[str, int] = dict(node.flags) if node is not None else {}
            path_closed = False
            index = 0
            while index < len(tokens):
                token = tokens[index]
                index += 1
                if token.startswith("--"):
                    if "=" in token:
                        flags.append(token.split("=", 1)[0])
                        continue
                    flags.append(token)
                    # 按树里登记的真实参数个数消费，不靠“下一个词像不像子命令”猜。
                    index += allowed.get(token, 0)
                    continue
                if token.startswith("-"):
                    continue
                if path_closed:
                    continue
                if node is not None and node.children:
                    child = node.children.get(token)
                    path.append(token)
                    node = child  # 未知的一段也记下来，交给漂移核对报
                    if child is not None:
                        allowed = {**allowed, **child.flags}
                    continue
                if node is None and not path and not flags:
                    path.append(token)
                path_closed = True
'''

OLD_PROBLEM = '''    node = root
    allowed = set(root.flags)
    for part in reference.path:
        child = node.children.get(part)
        if child is None:
            where = node.name or reference.module
            return (
                f"SKILL_DRIFT：{where} 不支持子命令 {part!r}"
                f"（支持：{', '.join(sorted(node.children)) or '无'}）"
            )
        node = child
        allowed |= node.flags
'''
NEW_PROBLEM = '''    node = root
    allowed = dict(root.flags)
    for part in reference.path:
        child = node.children.get(part)
        if child is None:
            where = node.name or reference.module
            return (
                f"SKILL_DRIFT：{where} 不支持子命令 {part!r}"
                f"（支持：{', '.join(sorted(node.children)) or '无'}）"
            )
        node = child
        allowed.update(node.flags)
'''

OLD_FLAGCHECK = '''    for flag in reference.flags:
        if flag not in allowed:
'''
NEW_FLAGCHECK = '''    for flag in reference.flags:
        # argparse 自动给每一层加 ``--help``；除它之外必须是树里登记过的开关。
        if flag == "--help":
            continue
        if flag not in allowed:
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c20_boolean_optional_action_and_help_are_supported(self) -> None:
        """``--no-strict`` 是 argparse 自动给的反向开关；``--help`` 每层都有（codex r4 P1）。"""
        surface = doctor._tool_surface()
        for command in (
            "{python} -m codist.drawing check drawings/DRW-0019.md --stage list --no-strict",
            "{python} -m codist.drawing audit DRW-0019 --no-strict",
            "{python} -m codist.impact status --help",
            "{python} -m codist.plan --help",
            "{python} -m codist.drawing check drawings/DRW-0019.md --help",
        ):
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                self.assertEqual(doctor._command_problem(reference, surface), "")

    def test_c21_flag_arity_decides_what_is_a_value(self) -> None:
        """``--root check frobnicate``：``check`` 是 ``--root`` 的值，``frobnicate`` 才是子命令（codex r4 P1）。"""
        surface = doctor._tool_surface()
        cases = (
            ("{python} -m codist.sources --root check frobnicate", True),
            ("{python} -m codist.sources --json frobnicate check", True),
            ("{python} -m codist.sources --root . check", False),
            ("{python} -m codist.sources --json check", False),
        )
        for command, should_drift in cases:
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                problem = doctor._command_problem(reference, surface)
                self.assertEqual(problem != "", should_drift, problem or "supported")
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in (
        (OLD_NODE, NEW_NODE),
        (OLD_ARG, NEW_ARG),
        (OLD_HELPERS, NEW_HELPERS),
        (OLD_PARSE, NEW_PARSE),
        (OLD_PROBLEM, NEW_PROBLEM),
        (OLD_FLAGCHECK, NEW_FLAGCHECK),
    ):
        assert source.count(old) == 1, f"锚点不唯一：{old[:50]}"
        source = source.replace(old, new)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 8 已应用：开关 arity / BooleanOptionalAction / --help")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
