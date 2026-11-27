"""一次性补丁 5：修正 c15 的期望（``-m codist <sub>`` 也必须带完整命令路径）。"""

from __future__ import annotations

from pathlib import Path

TARGET = Path(__file__).resolve().parents[4] / "tests" / "test_skills_inventory.py"

OLD = '''    def test_c15_unified_entry_subcommands_come_from_forward(self) -> None:
        """``{python} -m codist prd ...`` 与 ``-m codist.prd`` 是同一批子命令。"""
        surface = doctor._tool_surface()
        for path in (("prd",), ("claims",), ("drawing",), ("init",)):
            with self.subTest(path=path):
                reference = doctor.CommandRef(1, "codist.__main__", path)
                self.assertEqual(doctor._command_problem(reference, surface), "")
        unknown = doctor.CommandRef(1, "codist.__main__", ("frobnicate",))
        self.assertIn("SKILL_DRIFT", doctor._command_problem(unknown, surface))
'''
NEW = '''    def test_c15_unified_entry_subcommands_come_from_forward(self) -> None:
        """``-m codist <sub> …`` 与 ``-m codist.<sub> …`` 必须判出同一个结果（codex r3 P1）。"""
        surface = doctor._tool_surface()
        for path, flags in (
            (("drawing", "registry", "rebuild"), ("--check",)),
            (("prd", "check"), ("--root",)),
            (("plan",), ("--check",)),
            (("init",), ()),
        ):
            with self.subTest(path=path):
                reference = doctor.CommandRef(1, "codist.__main__", path, flags)
                self.assertEqual(doctor._command_problem(reference, surface), "")
        for path in (("prd", "frobnicate"), ("claims",), ("frobnicate",)):
            with self.subTest(path=path):
                reference = doctor.CommandRef(1, "codist.__main__", path)
                self.assertIn("SKILL_DRIFT", doctor._command_problem(reference, surface))
'''


def main() -> int:
    source = TARGET.read_text(encoding="utf-8")
    assert source.count(OLD) == 1, "c15 锚点不唯一"
    TARGET.write_text(source.replace(OLD, NEW), encoding="utf-8", newline="\n")
    print("c15 已按真实 CLI 形状修正")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
