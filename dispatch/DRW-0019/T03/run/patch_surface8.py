"""一次性补丁 9（r5）：父层 ``--help`` 合法；arity 消费遇到 ``-`` 开头就停。

- ``codist.prd --help`` / ``drawing registry --help`` / ``sources --help``：真实 parser 退 0，
  但检查器在“需要子命令”处先拒了。改成：路径本身合法且带 ``--help`` 时，允许停在有子命令的层。
- ``sources --root --frobnicate check``：argparse 不会把 ``--frobnicate`` 当成 ``--root`` 的值
  （option-like token 不算值），检查器却按 arity 盲跳，把非法开关吞了。改成遇到 ``-`` 开头就停。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD_CONSUME = '''                    flags.append(token)
                    # 按树里登记的真实参数个数消费，不靠“下一个词像不像子命令”猜。
                    index += allowed.get(token, 0)
                    continue
'''
NEW_CONSUME = '''                    flags.append(token)
                    # 按树里登记的真实参数个数消费；但 argparse 不会把 ``-`` 开头的
                    # token 当值（缺值就是错），所以遇到 option-like token 就停，
                    # 让后面的非法开关仍然被核对（codex r5 P1）。
                    remaining = allowed.get(token, 0)
                    while (
                        remaining > 0
                        and index < len(tokens)
                        and not tokens[index].startswith("-")
                    ):
                        index += 1
                        remaining -= 1
                    continue
'''

OLD_NEED = '''    if node.children:
        return (
            f"SKILL_DRIFT：{reference.module} {' '.join(reference.path)} 需要子命令"
            f"（支持：{', '.join(sorted(node.children))}）"
        )
'''
NEW_NEED = '''    # argparse 的 ``--help`` 在任何一层都能直接退 0：路径合法且带 help 时，
    # 允许停在还有子命令的层；路径本身非法（未知子命令）仍在上面的循环里被拒。
    if node.children and "--help" not in reference.flags:
        return (
            f"SKILL_DRIFT：{reference.module} {' '.join(reference.path)} 需要子命令"
            f"（支持：{', '.join(sorted(node.children))}）"
        )
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c22_parent_level_help_is_supported(self) -> None:
        """``prd --help`` 在父层就退 0；但非法路径带 help 仍要判漂移（codex r5 P1）。"""
        surface = doctor._tool_surface()
        for command in (
            "{python} -m codist.prd --help",
            "{python} -m codist.drawing registry --help",
            "{python} -m codist.sources --help",
            "{python} -m codist.milestones --help",
        ):
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                self.assertEqual(doctor._command_problem(reference, surface), "")
        for command in (
            "{python} -m codist.prd frobnicate --help",
            "{python} -m codist.prd --frobnicate --help",
        ):
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                self.assertIn(
                    "SKILL_DRIFT", doctor._command_problem(reference, surface)
                )

    def test_c23_missing_value_before_an_unknown_flag_is_still_checked(self) -> None:
        """``--root --frobnicate``：argparse 不会把 ``--frobnicate`` 当值（codex r5 P1）。"""
        surface = doctor._tool_surface()
        for command in (
            "{python} -m codist.sources --root --frobnicate check",
            "{python} -m codist.plan --root --frobnicate",
        ):
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                self.assertIn(
                    "SKILL_DRIFT", doctor._command_problem(reference, surface)
                )
        ok = doctor.skill_commands("{python} -m codist.plan --root . --check\\n", surface)[0]
        self.assertEqual(doctor._command_problem(ok, surface), "")
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in ((OLD_CONSUME, NEW_CONSUME), (OLD_NEED, NEW_NEED)):
        assert source.count(old) == 1, f"锚点不唯一：{old[:40]}"
        source = source.replace(old, new)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 9 已应用：父层 --help / 缺值时停在 option-like token")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
