"""补丁 17（r13 P2）：未配对的反引号串当普通文本跳过，别吞掉后面的合法行内 span。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD = '''        else:
            # 未闭合的行内代码：到行尾
            spans.append((index + run, len(line)))
            break
    return spans
'''
NEW = '''        else:
            # 找不到等长闭合：这个反引号串只是普通文本，继续往后找（r13 P2）。
            index += run
    return spans
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c48_unmatched_backtick_does_not_swallow_a_later_span(self) -> None:
        """行首孤立反引号是普通文本，后面的双反引号 span 仍然成立（codex r13 P2）。"""
        self.assertEqual(
            _args("A lone ` before ``{python} -m codist.sources check``"),
            ("check",),
        )
        self.assertEqual(
            _problem("A lone ` before ``{python} -m codist.sources check``"), ""
        )
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD) == 1, "行内 span 锚点不唯一"
    DOCTOR.write_text(source.replace(OLD, NEW), encoding="utf-8", newline="\n")
    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    TESTS.write_text(text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR),
                     encoding="utf-8", newline="\n")
    print("补丁 17 已应用：孤立反引号回退为普通文本")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
