"""补丁 18（r14 P1）：CommonMark 的反斜杠转义——被转义的反引号不是代码分隔符。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD = '''def _code_spans(line: str) -> list[tuple[int, int]]:
    """这一行里的行内代码 span（``(内容起, 内容止)``，不含反引号本身）。

    先确定 span 范围，再看命令落在哪里——不要求反引号紧贴命令（r11 P1）。
    """
    spans: list[tuple[int, int]] = []
    index = 0
    while index < len(line):
        if line[index] != "`":
            index += 1
            continue
'''
NEW = '''def _escaped(line: str, index: int) -> bool:
    """这个位置的字符是否被反斜杠转义（前面有奇数个反斜杠；CommonMark 同此）。"""
    count = 0
    while index - 1 - count >= 0 and line[index - 1 - count] == "\\\\":
        count += 1
    return count % 2 == 1


def _code_spans(line: str) -> list[tuple[int, int]]:
    """这一行里的行内代码 span（``(内容起, 内容止)``，不含反引号本身）。

    先确定 span 范围，再看命令落在哪里——不要求反引号紧贴命令（r11 P1）；
    被反斜杠转义的反引号不是分隔符（r14 P1）。
    """
    spans: list[tuple[int, int]] = []
    index = 0
    while index < len(line):
        if line[index] != "`" or _escaped(line, index):
            index += 1
            continue
'''
OLD_CLOSE = '''            if line[close] == "`":
                other = 0
'''
NEW_CLOSE = '''            if line[close] == "`" and not _escaped(line, close):
                other = 0
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c49_escaped_backtick_is_not_a_code_delimiter(self) -> None:
        """被反斜杠转义的反引号不是代码分隔符（codex r14 P1）。"""
        self.assertIn(
            "SKILL_DRIFT",
            _problem("An escaped \\\\` before `{python} -m codist.sources check]`"),
        )
        # 偶数个反斜杠是字面反斜杠，后面的反引号重新成为分隔符
        self.assertIn(
            "SKILL_DRIFT",
            _problem("Even \\\\\\\\ before `{python} -m codist.sources check]`"),
        )
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in ((OLD, NEW), (OLD_CLOSE, NEW_CLOSE)):
        assert source.count(old) == 1, f"锚点不唯一：{old[:40]}"
        source = source.replace(old, new)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")
    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    TESTS.write_text(text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR),
                     encoding="utf-8", newline="\n")
    print("补丁 18 已应用：反斜杠转义的反引号")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
