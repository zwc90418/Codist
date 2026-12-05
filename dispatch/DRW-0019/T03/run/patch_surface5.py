"""一次性补丁 6（r3 收尾）：内联带默认参数的 helper、``return`` 不截断整段 walk。

- ``dsh_bridge._arguments(argv=None)`` 以前不满足“零参数”条件，整棵命令树缺席；
- ``_block`` 遇到分支里的 ``return`` 会停掉整段 walk，后面的 ``add_argument`` 可能被漏掉。
  改成“return 只结束当前子块”，函数级返回值单独记住。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD_INIT = '''        self.created: list[_CommandNode] = []
        self.depth = 0
'''
NEW_INIT = '''        self.created: list[_CommandNode] = []
        self.returned: object = _UNKNOWN
        self.depth = 0
'''

OLD_RETURN = '''            elif isinstance(statement, ast.Return):
                return self._expr(statement.value, env) if statement.value else _UNKNOWN
'''
NEW_RETURN = '''            elif isinstance(statement, ast.Return):
                # 只结束当前子块：``if ...: return`` 之后仍可能有 add_argument。
                self.returned = (
                    self._expr(statement.value, env) if statement.value else _UNKNOWN
                )
                break
'''

OLD_INLINE = '''        function = self.functions.get(name) if isinstance(func, ast.Name) else None
        if function is not None and not any(
            argument.arg for argument in function.args.args
        ):
            if self.depth >= 4:  # pragma: no cover - 防内联成环
                return _UNKNOWN
            self.depth += 1
            try:
                return self._block(function.body, {})
            finally:
                self.depth -= 1
'''
NEW_INLINE = '''        function = self.functions.get(name) if isinstance(func, ast.Name) else None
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

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c18_command_tree_covers_the_capability_inventory(self) -> None:
        """树是判据的严格超集：``enumerate_inventory`` 里每个子命令/开关都必须在树里。"""
        from codist.checklist import enumerate_inventory

        surface = doctor._tool_surface()
        missing: list[str] = []
        for capability in enumerate_inventory():
            if not capability.startswith("cli:codist."):
                continue
            body = capability[len("cli:"):]
            module, _, rest = body.partition("#")
            root = surface.get(module)
            if root is None:
                missing.append(f"{module}: 没有命令树")
                continue
            nodes = [root]
            for node in nodes:
                nodes.extend(node.children.values())
            if rest.startswith("opt:"):
                flag = rest[len("opt:"):]
                if not any(flag in node.flags for node in nodes):
                    missing.append(capability)
            elif rest:
                if not any(node.name == rest for node in nodes if node is not root):
                    missing.append(capability)
        self.assertEqual(missing, [])

    def test_c19_helper_with_default_arguments_is_inlined(self) -> None:
        """``dsh_bridge`` 的 parser 建在 ``_arguments(argv=None)`` 里（codex r3 抽检同类）。"""
        surface = doctor._tool_surface()
        root = surface.get("codist.dsh_bridge")
        self.assertIsNotNone(root)
        self.assertIn("new", root.children)
        self.assertTrue(root.children["new"].flags)
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in ((OLD_INIT, NEW_INIT), (OLD_RETURN, NEW_RETURN), (OLD_INLINE, NEW_INLINE)):
        assert source.count(old) == 1, f"锚点不唯一：{old[:40]}"
        source = source.replace(old, new)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 6 已应用：默认参数内联 + return 不截断 walk + 覆盖性/一致性测试")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
