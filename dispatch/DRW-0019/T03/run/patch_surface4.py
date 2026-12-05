"""一次性补丁 4（r3）：命令树接入正式入口、统一入口挂目标模块树、前置开关不吞子命令。

三处都是 codex r3 的实测发现：

- P1-A ``check_skills`` 调 ``skill_commands(entry.text)`` 时漏传树 → 多级路径误报；
- P1-B ``codist.__main__`` 只重建转发名，没挂目标模块的树 → ``-m codist plan --check`` 误报、
  ``-m codist prd frobnicate`` 漏报；
- P2-A 开关出现在子命令前时，路径解析停住 → ``sources --root . check`` 误报。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD_CALL = "        for reference in skill_commands(entry.text):\n"
NEW_CALL = "        for reference in skill_commands(entry.text, surface):\n"

OLD_SURFACE_END = '''        root = _static_surface(path.read_text(encoding="utf-8", errors="replace"))
        if root is not None:
            surface[module] = root
    return surface
'''
NEW_SURFACE_END = '''        root = _static_surface(path.read_text(encoding="utf-8", errors="replace"))
        if root is not None:
            surface[module] = root
    # ``python -m codist <sub>`` 的 ``<sub>`` 直接复用目标模块的整棵命令树：
    # 统一入口与模块入口必须判出同一个结果（codex r3 P1）。
    entry = surface.get("codist.__main__")
    if entry is not None:
        for name, node in list(entry.children.items()):
            target = surface.get(f"codist.{name}")
            if target is not None:
                entry.children[name] = target
    return surface
'''

OLD_LOOP = '''            path_closed = False
            for token in tokens:
                if token.startswith("--"):
                    flags.append(token.split("=", 1)[0])
                    continue
                if token.startswith("-"):
                    continue
                if path_closed:
                    # 路径结束后的裸词是位置参数或开关的值；开关本身还要继续扫。
                    continue
                if node is not None and node.children and not flags:
                    child = node.children.get(token)
                    path.append(token)
                    node = child  # 未知的一段也记下来，交给漂移核对报
                    continue
                if node is None and not path and not flags:
                    path.append(token)
                path_closed = True
'''
NEW_LOOP = '''            path_closed = False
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

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c16_check_skills_uses_the_command_tree(self) -> None:
        """正式入口（``check_skills``）也要走树：多级路径与统一入口都不许误报（codex r3 P1）。"""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "skills-root"
        shutil.copytree(FIXTURES / "complete", root)
        target = root / "skills" / "codist-supervisor" / "SKILL.md"
        target.write_text(
            target.read_text(encoding="utf-8")
            + "\\n```bat\\n"
            + "{python} -m codist.drawing registry rebuild --check\\n"
            + "{python} -m codist prd check prd/PRD-0001.md --root .\\n"
            + "{python} -m codist plan --check\\n"
            + "```\\n",
            encoding="utf-8",
            newline="\\n",
        )
        self.assertEqual(doctor.check_skills(root).findings, [])

    def test_c17_flags_before_the_subcommand_do_not_hide_it(self) -> None:
        """``sources --root . check`` 是真实 CLI；前置开关不许吞掉子命令（codex r3 P2）。"""
        surface = doctor._tool_surface()
        parsed = doctor.skill_commands("{python} -m codist.sources --root . check\\n", surface)[0]
        self.assertEqual(parsed.path, ("check",))
        self.assertEqual(parsed.flags, ("--root",))
        self.assertEqual(doctor._command_problem(parsed, surface), "")
        boolean = doctor.skill_commands("{python} -m codist.sources --json check\\n", surface)[0]
        self.assertEqual(boolean.path, ("check",))
'''

OLD_IMPORTS = "import contextlib\nimport io\nimport re\nimport unittest\n"
NEW_IMPORTS = "import contextlib\nimport io\nimport re\nimport shutil\nimport tempfile\nimport unittest\n"


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD_CALL) == 1, "check_skills 锚点不唯一"
    source = source.replace(OLD_CALL, NEW_CALL)
    assert source.count(OLD_SURFACE_END) == 1, "_tool_surface 锚点不唯一"
    source = source.replace(OLD_SURFACE_END, NEW_SURFACE_END)
    assert source.count(OLD_LOOP) == 1, "skill_commands 锚点不唯一"
    source = source.replace(OLD_LOOP, NEW_LOOP)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(OLD_IMPORTS) == 1, "测试 import 锚点不唯一"
    text = text.replace(OLD_IMPORTS, NEW_IMPORTS)
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 4 已应用：树接入 check_skills / 统一入口挂目标树 / 前置开关 lookahead")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
