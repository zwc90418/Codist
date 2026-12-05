"""补丁 19（r15 P1）：代码 span 内的反斜杠是字面量，闭合反引号不套用转义规则。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD = '''            if line[close] == "`" and not _escaped(line, close):
                other = 0
'''
NEW = '''            if line[close] == "`":
                # span 内的反斜杠是字面量：闭合匹配只看反引号串长度（r15 P1）。
                other = 0
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c50_backslash_inside_a_span_is_literal(self) -> None:
        """代码 span 内不处理转义：闭合反引号照常闭合（codex r15 P1）。"""
        command = "`prefix\\\\` `{python} -m codist.sources check]`"
        self.assertIn("SKILL_DRIFT", _problem(command))
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD) == 1, "闭合匹配锚点不唯一"
    DOCTOR.write_text(source.replace(OLD, NEW), encoding="utf-8", newline="\n")
    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    TESTS.write_text(text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR),
                     encoding="utf-8", newline="\n")
    print("补丁 19 已应用：span 内反斜杠是字面量")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
