"""补丁 16（r12）：反引号围栏的 info string 不能含反引号。

`` ```{python} … ``` `` 是行内代码（CommonMark：反引号围栏的 info string 不许有反引号），
不是开围栏。否则整行会被当成围栏头跳过，非法命令漏检。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD = '''    if run < 3:
        return None
    return char, run, stripped[run:]
'''
NEW = '''    if run < 3:
        return None
    if char == "`" and "`" in stripped[run:]:
        # CommonMark：反引号围栏的 info string 不能含反引号——这是行内代码，不是围栏。
        return None
    return char, run, stripped[run:]
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c47_backtick_fence_info_cannot_contain_backticks(self) -> None:
        """`` ```{python} … ``` `` 是行内代码，不是开围栏（codex r12 P1）。"""
        self.assertIn(
            "SKILL_DRIFT",
            _problem("```{python} -m codist.sources check]```"),
        )
        self.assertIn(
            "SKILL_DRIFT",
            _problem("````{python} -m codist.sources check]````"),
        )
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD) == 1, "围栏判定锚点不唯一"
    DOCTOR.write_text(source.replace(OLD, NEW), encoding="utf-8", newline="\n")
    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    TESTS.write_text(text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR),
                     encoding="utf-8", newline="\n")
    print("补丁 16 已应用：反引号围栏 info string 不含反引号")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
