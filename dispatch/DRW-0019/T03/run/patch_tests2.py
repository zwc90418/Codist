"""一次性补丁：补 r2 指出的三条边（选择阶段读失败、循环条件开关、多级子命令）。

- ``RuleBlock.test_c13``：多候选里有一个读不到时，选择阶段就阻塞（不是只看选中的那个）。
- ``SkillDrift.test_c13``：``arch`` 循环里的条件开关只属于各自子命令。
- ``SkillDrift.test_c14``：``drawing registry rebuild`` 是多级路径，``frobnicate`` 是漂移。
- ``SkillDrift.test_c15``：统一入口 ``{python} -m codist prd ...`` 的子命令表来自 FORWARD。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]

RULES_ANCHOR = "\n\nclass RuleCheck(_ProjectCase):"
RULES_ADD = '''
    def test_c13_unreadable_candidate_blocks_the_selection(self) -> None:
        """多候选里有一个读不到：选择阶段就阻塞，不许拿“读不到”当“没有块”（codex r2 P1）。"""
        root = self.project({"AGENTS.md": "# A\\n", "CLAUDE.md": "# C\\n"})
        original = Path.read_bytes

        def fake(path: Path) -> bytes:
            if path.name == "CLAUDE.md":
                raise OSError(13, "permission denied")
            return original(path)

        with mock.patch.object(Path, "read_bytes", fake):
            target, reason = doctor.select_rule_file(root)
            self.assertIsNone(target)
            self.assertIn("读不到", reason)
            with self.assertRaises(doctor.RuleDecisionRequired):
                doctor.inject_rules(root, confirmed=True)
        self.assertEqual((root / "AGENTS.md").read_text(encoding="utf-8"), "# A\\n")
        self.assertEqual((root / "CLAUDE.md").read_text(encoding="utf-8"), "# C\\n")
'''

SKILLS_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
SKILLS_ADD = '''
    def test_c13_conditional_flag_in_a_loop_is_per_subcommand(self) -> None:
        """``arch`` 的 ``--placeholder`` 只属于 ``check``（codex r2 P1）。"""
        surface = doctor._tool_surface()
        self.assertEqual(
            doctor._command_problem(
                doctor.CommandRef(1, "codist.arch", ("check",), ("--placeholder",)),
                surface,
            ),
            "",
        )
        for path, flag in (
            (("register",), "--placeholder"),
            (("check",), "--no-placeholder"),
        ):
            with self.subTest(path=path, flag=flag):
                problem = doctor._command_problem(
                    doctor.CommandRef(1, "codist.arch", path, (flag,)), surface
                )
                self.assertIn("SKILL_DRIFT", problem)
                self.assertIn(flag, problem)

    def test_c14_nested_subcommand_path_is_kept(self) -> None:
        """``drawing registry rebuild`` 是多级路径；``registry frobnicate`` 是漂移（codex r2 P1）。"""
        surface = doctor._tool_surface()
        good = doctor.CommandRef(
            1, "codist.drawing", ("registry", "rebuild"), ("--check",)
        )
        self.assertEqual(doctor._command_problem(good, surface), "")
        bad = doctor.CommandRef(1, "codist.drawing", ("registry", "frobnicate"), ())
        self.assertIn("SKILL_DRIFT", doctor._command_problem(bad, surface))
        parsed = doctor.skill_commands(
            "{python} -m codist.drawing registry rebuild --check\\n", surface
        )[0]
        self.assertEqual(parsed.path, ("registry", "rebuild"))
        self.assertEqual(parsed.flags, ("--check",))
        # 叶子层的开关不许串到父层
        wrong = doctor.CommandRef(1, "codist.drawing", ("registry",), ("--check",))
        self.assertIn("SKILL_DRIFT", doctor._command_problem(wrong, surface))

    def test_c15_unified_entry_subcommands_come_from_forward(self) -> None:
        """``{python} -m codist prd ...`` 与 ``-m codist.prd`` 是同一批子命令。"""
        surface = doctor._tool_surface()
        for path in (("prd",), ("claims",), ("drawing",), ("init",)):
            with self.subTest(path=path):
                reference = doctor.CommandRef(1, "codist.__main__", path)
                self.assertEqual(doctor._command_problem(reference, surface), "")
        unknown = doctor.CommandRef(1, "codist.__main__", ("frobnicate",))
        self.assertIn("SKILL_DRIFT", doctor._command_problem(unknown, surface))
'''


def main() -> int:
    rules = ROOT / "tests" / "test_rules_injection.py"
    text = rules.read_text(encoding="utf-8")
    assert text.count(RULES_ANCHOR) == 1, "RuleBlock 锚点不唯一"
    rules.write_text(
        text.replace(RULES_ANCHOR, RULES_ADD + RULES_ANCHOR), encoding="utf-8", newline="\n"
    )

    skills = ROOT / "tests" / "test_skills_inventory.py"
    text = skills.read_text(encoding="utf-8")
    assert text.count(SKILLS_ANCHOR) == 1, "SkillDrift 锚点不唯一"
    skills.write_text(
        text.replace(SKILLS_ANCHOR, SKILLS_ADD + SKILLS_ANCHOR),
        encoding="utf-8",
        newline="\n",
    )
    print("已补 4 条测试：选择阶段读失败 / 循环条件开关 / 多级子命令 / FORWARD")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
