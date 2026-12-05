"""一次性补丁 15（r11）：代码范围内的 `#`、行内 span 范围、围栏字符与长度、单引号反斜杠。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD_FLUSH = '''        token = "".join(buffer)
        if not quoted:
            if token.startswith("#"):
                return False
            if not literal:
                token = _strip_token(token)
                if not token:
                    return False
'''
NEW_FLUSH = '''        token = "".join(buffer)
        if not quoted:
            if token.startswith("#") and not literal:
                return False
            if not literal:
                token = _strip_token(token)
                if not token:
                    return False
'''

OLD_QUOTE = '''        if quote:
            if char == quote:
                quote = ""
            elif char == "\\\\":
                escape = True
            else:
                buffer.append(char)
            continue
'''
NEW_QUOTE = '''        if quote:
            if char == quote:
                quote = ""
            elif char == "\\\\" and quote == '"':
                # 只有双引号有转义；单引号里反斜杠是字面量（r11 P2）。
                escape = True
            else:
                buffer.append(char)
            continue
'''

OLD_SKILL = '''def _inline_span_length(line: str, position: int) -> int:
    """命令前面紧贴的反引号个数（Markdown 行内代码分隔符）；0 = 不在行内代码里。"""
    length = 0
    index = position - 1
    while index >= 0 and line[index] == "`":
        length += 1
        index -= 1
    return length


def _cut_inline_span(rest: str, span: int) -> str:
    """截到与开头等长的反引号串为止（找不到就取到行尾）。"""
    index = 0
    while index < len(rest):
        if rest[index] == "`":
            run = 0
            while index + run < len(rest) and rest[index + run] == "`":
                run += 1
            if run == span:
                return rest[:index]
            index += run
            continue
        index += 1
    return rest
'''

NEW_SKILL = '''def _code_spans(line: str) -> list[tuple[int, int]]:
    """这一行里的行内代码 span（``(内容起, 内容止)``，不含反引号本身）。

    先确定 span 范围，再看命令落在哪里——不要求反引号紧贴命令（r11 P1）。
    """
    spans: list[tuple[int, int]] = []
    index = 0
    while index < len(line):
        if line[index] != "`":
            index += 1
            continue
        run = 0
        while index + run < len(line) and line[index + run] == "`":
            run += 1
        close = index + run
        while close < len(line):
            if line[close] == "`":
                other = 0
                while close + other < len(line) and line[close + other] == "`":
                    other += 1
                if other == run:
                    spans.append((index + run, close))
                    index = close + other
                    break
                close += other
                continue
            close += 1
        else:
            # 未闭合的行内代码：到行尾
            spans.append((index + run, len(line)))
            break
    return spans


def _fence_marker(line: str) -> tuple[str, int, str] | None:
    """``(` 或 ~, 长度, 结尾内容)``；不是围栏行返回 ``None``。"""
    stripped = line.strip()
    if not stripped:
        return None
    char = stripped[0]
    if char not in ("`", "~"):
        return None
    run = 0
    while run < len(stripped) and stripped[run] == char:
        run += 1
    if run < 3:
        return None
    return char, run, stripped[run:]
'''

OLD_SKILL_LOOP = '''    references: list[CommandRef] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fenced = not fenced
            continue
        for match in _COMMAND_RE.finditer(line):
            module = match.group(1) or "__main__"
            rest = line[match.end():]
            span = _inline_span_length(line, match.start())
            if not fenced and span:
                rest = _cut_inline_span(rest, span)
                literal = True
            else:
                literal = fenced
            tokens, error = _split_command_tokens(rest, literal=literal)
            references.append(
                CommandRef(number, f"codist.{module}", tuple(tokens), error)
            )
'''
NEW_SKILL_LOOP = '''    references: list[CommandRef] = []
    fence_char = ""
    fence_len = 0
    for number, line in enumerate(text.splitlines(), 1):
        marker = _fence_marker(line)
        if fence_char:
            # 只有“同字符、长度不短于开头、行尾无内容”的围栏行才关闭（r11 P1）。
            if (
                marker is not None
                and marker[0] == fence_char
                and marker[1] >= fence_len
                and not marker[2].strip()
            ):
                fence_char, fence_len = "", 0
            continue
        if marker is not None:
            fence_char, fence_len = marker[0], marker[1]
            continue
        spans = _code_spans(line)
        for match in _COMMAND_RE.finditer(line):
            module = match.group(1) or "__main__"
            span = next(
                (item for item in spans if item[0] <= match.start() < item[1]), None
            )
            if span is not None:
                rest = line[match.end():span[1]]
                literal = True
            else:
                rest = line[match.end():]
                literal = False
            tokens, error = _split_command_tokens(rest, literal=literal)
            references.append(
                CommandRef(number, f"codist.{module}", tuple(tokens), error)
            )
'''

TEST_ADD = '''
    def test_c43_hash_in_a_code_range_is_an_argument(self) -> None:
        """代码范围里的 ``#`` 是实参，不是注释（codex r11 P1）。"""
        self.assertIn(
            "SKILL_DRIFT",
            _problem("```sh\\n{python} -m codist.plan # --frobnicate\\n```\\n"),
        )
        self.assertIn(
            "SKILL_DRIFT",
            _problem("```sh\\n{python} -m codist.plan # ;\\n```\\n"),
        )

    def test_c44_inline_span_may_have_spaces_around_the_command(self) -> None:
        """``  ` {python} … check] ` `` 也是行内代码（codex r11 P1）。"""
        self.assertIn(
            "SKILL_DRIFT", _problem("` {python} -m codist.sources check] `")
        )

    def test_c45_fence_type_and_length_are_tracked(self) -> None:
        """``~~~`` 围栏里的 ``` 不关闭围栏；四反引号里的三反引号同样（codex r11 P1）。"""
        self.assertIn(
            "SKILL_DRIFT",
            _problem("~~~sh\\n```\\n{python} -m codist.sources check]\\n~~~\\n"),
        )
        self.assertIn(
            "SKILL_DRIFT",
            _problem("````text\\n```\\n{python} -m codist.sources check]\\n````\\n"),
        )

    def test_c46_single_quotes_keep_backslashes(self) -> None:
        """单引号里反斜杠是字面量，合法 plain 命令不许误拒（codex r11 P2）。"""
        self.assertEqual(
            _problem("```sh\\n{python} -m codist.sources --root '\\\\dir' check\\n```\\n"),
            "",
        )
        self.assertEqual(
            _args("```sh\\n{python} -m codist.sources --root 'a\\\\\\"b' check\\n```\\n")[1],
            'a\\\\"b',
        )
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in ((OLD_FLUSH, NEW_FLUSH), (OLD_QUOTE, NEW_QUOTE)):
        assert source.count(old) == 1, f"锚点不唯一：{old[:40]}"
        source = source.replace(old, new)
    # 用新函数替换两个旧 helper，并把 loop 换掉
    start = source.index("def _inline_span_length(")
    end = source.index("def skill_commands(")
    source = source[:start] + NEW_SKILL + "\n\n" + source[end:]
    assert source.count(OLD_SKILL_LOOP) == 1, "skill_commands loop 锚点不唯一"
    source = source.replace(OLD_SKILL_LOOP, NEW_SKILL_LOOP)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 15 已应用：代码范围 # / 行内 span / 围栏类型 / 单引号反斜杠")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
