"""一次性补丁 13b：按当前源码的实际形状替换词法与围栏上下文（r9 五条）。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

NEW_LEXER = '''#: shell 的控制符 / 重定向：引号外出现即“这条命令到此为止”。
_CONTROL_CHARS = frozenset(";&|<>")


def _split_command_tokens(rest: str, *, literal: bool = False) -> list[str]:
    """命令短语的引号感知词法。

    - 引号内原样保留（空格、``#``、``)``、反引号都是实参），双引号里支持反斜杠转义；
    - 引号外 ``#`` 起注释、``;`` / ``&`` / ``|`` / ``<`` / ``>`` 是命令边界（r9 P2）；
    - ``literal=True``（围栏代码块里）不裁剪任何标点：``check]`` 就是 ``check]``（r9 P1）；
    - 行内代码（``literal=False``）才裁掉正文标点（``。``/``)`` 之类）。
    """
    tokens: list[str] = []
    buffer: list[str] = []
    quote = ""
    quoted = False
    started = False
    escape = False

    def flush() -> bool:
        nonlocal buffer, quoted, started
        if not started:
            return True
        token = "".join(buffer)
        if not quoted:
            if token.startswith("#") or token in _STOP_TOKENS:
                return False
            if not literal:
                token = _strip_token(token)
                if not token:
                    return False
        tokens.append(token)
        buffer, quoted, started = [], False, False
        return True

    for char in rest:
        if escape:
            buffer.append(char)
            escape = False
            started = True
            continue
        if quote:
            if char == quote:
                quote = ""
            elif char == "\\\\" and quote == '"':
                escape = True
            else:
                buffer.append(char)
            continue
        if char == "\\\\":
            escape = True
            started = True
            continue
        if char in ("'", '"'):
            quote = char
            quoted = True
            started = True
            continue
        if char.isspace():
            if not flush():
                return tokens
            continue
        if char in _CONTROL_CHARS:
            flush()
            return tokens
        buffer.append(char)
        started = True
    flush()
    return tokens
'''

NEW_SKILL = '''def skill_commands(text: str) -> list[CommandRef]:
    """抽出每条 ``{python} -m codist.X`` 的模块与**原始 token**。

    不做 argparse 语义解释：token 原样交给真实 parser 判。词法只做三件事：
    围栏上下文（围栏内的反引号/标点是实参）、引号与转义、引号外的注释与命令边界。
    """
    references: list[CommandRef] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        for match in _COMMAND_RE.finditer(line):
            # ``{python} -m codist init`` 是统一入口的真实形态，按 ``__main__`` 记。
            module = match.group(1) or "__main__"
            rest = line[match.end():]
            # 行内反引号里的命令到反引号为止；围栏里的反引号是实参，不截（r9 P1）。
            if not fenced and "`" in rest:
                rest = rest.split("`", 1)[0]
            references.append(
                CommandRef(
                    number,
                    f"codist.{module}",
                    tuple(_split_command_tokens(rest, literal=fenced)),
                )
            )
    return references
'''

OLD_HELP = '''    argv = list(reference.args)
    module = reference.module
    forwarded = ""
'''
NEW_HELP = '''    argv = list(reference.args)
    module = reference.module
    forwarded = ""
    if module == "codist.__main__" and argv and argv[0] in ("-h", "--help"):
        # 统一入口的 help 在 parse_args 之前就返回，截获不到 parser 但命令是合法的。
        return ""
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c37_escaped_quote_inside_double_quotes(self) -> None:
        """双引号里的反斜杠转义不是闭引号（codex r9 P1）。"""
        command = '{python} -m codist.plan --root "a\\\\" # b" --frobnicate'
        self.assertIn("SKILL_DRIFT", _problem(command))

    def test_c38_backtick_inside_quotes_is_literal(self) -> None:
        """围栏里 ``--root '`'`` 的反引号是实参，不许截断（codex r9 P1）。"""
        command = "```sh\\n{python} -m codist.plan --root '`' --frobnicate\\n```\\n"
        self.assertIn("SKILL_DRIFT", _problem(command))

    def test_c39_fenced_tokens_keep_their_punctuation(self) -> None:
        """围栏里 ``check]`` 就是 ``check]``，不许裁成合法子命令（codex r9 P1）。"""
        command = "```sh\\n{python} -m codist.sources check]\\n```\\n"
        self.assertIn("SKILL_DRIFT", _problem(command))
        self.assertEqual(_args("`{python} -m codist.sources check`。"), ("check",))

    def test_c40_unified_entry_help_is_supported(self) -> None:
        """``{python} -m codist --help`` 在 parse_args 之前就退 0（codex r9 P2）。"""
        for command in ("{python} -m codist --help", "{python} -m codist -h"):
            with self.subTest(command=command):
                self.assertEqual(_problem(command), "")

    def test_c41_control_characters_end_the_command(self) -> None:
        """``--check; echo done`` / ``--check>out`` 只有 ``--check`` 交给 CLI（codex r9 P2）。"""
        for command in (
            "{python} -m codist.plan --check; echo done",
            "{python} -m codist.plan --check>out",
            "{python} -m codist.plan --check&&echo done",
        ):
            with self.subTest(command=command):
                self.assertEqual(_args(command)[-1], "--check")
        self.assertIn(
            "SKILL_DRIFT", _problem("{python} -m codist.plan --check; --frobnicate")
        )
'''


def replace_block(source: str, start: str, end: str, new: str) -> str:
    first = source.index(start)
    last = source.index(end, first)
    return source[:first] + new + "\n" + source[last:]


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD_HELP) == 1, "help 锚点不唯一"
    source = source.replace(OLD_HELP, NEW_HELP)
    source = replace_block(source, "def _split_command_tokens(", "def skill_commands(", NEW_LEXER)
    source = replace_block(source, "def skill_commands(", "class _ParserCapture:", NEW_SKILL)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 13b 已应用：围栏/转义/控制符/统一入口 help")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
