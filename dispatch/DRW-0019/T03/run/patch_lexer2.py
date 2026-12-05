"""一次性补丁 13（r9）：围栏上下文、转义引号、控制符边界、统一入口 help。

r9 的五条都出在**词法**：

- P1-1 转义引号（``--root "a\\" # b"``）被当成闭引号 → 加反斜杠转义；
- P1-2 无条件按反引号截断 → 只在**非围栏**的行内代码里截；
- P1-3 围栏里的参数被裁掉尾部标点（``check]`` → ``check``）→ 围栏内 token 原样保留；
- P2-1 ``-m codist --help`` 在 parse_args 前就返回 → 单独按 help 接受；
- P2-2 连接符/重定向只有独立 token 才生效 → ``;|&<>`` 在引号外一律是命令边界。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD_LEXER = '''def _split_command_tokens(rest: str) -> list[str]:
    """命令短语的引号感知词法：引号内原样保留，引号外按 shell 的终止符截断。

    - ``--root="a b"`` 是一个 token（引号内的空格不切）；
    - 引号内的 ``#`` / ``)`` 是实参，不裁剪、不当注释（r8 P1）；
    - 引号外的 ``#``、``&&``、``|``、``;``、``>`` 结束整条命令；
    - 未加引号的 token 才裁掉正文标点（``。``/``)`` 之类）。
    """
    tokens: list[str] = []
    buffer: list[str] = []
    quote = ""
    quoted = False
    started = False

    def flush() -> bool:
        nonlocal buffer, quoted, started
        if not started:
            return True
        token = "".join(buffer)
        if not quoted:
            token = _strip_token(token)
            if not token or token in _STOP_TOKENS or token.startswith("#"):
                return False
        tokens.append(token)
        buffer, quoted, started = [], False, False
        return True

    for char in rest:
        if quote:
            if char == quote:
                quote = ""
            else:
                buffer.append(char)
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
        buffer.append(char)
        started = True
    flush()
    return tokens
'''

NEW_LEXER = '''#: shell 的控制符 / 重定向：引号外出现即“这条命令到此为止”。
_CONTROL_CHARS = frozenset(";&|<>")


def _split_command_tokens(rest: str, *, literal: bool = False) -> list[str]:
    """命令短语的引号感知词法。

    - 引号内原样保留（空格、``#``、``)``、反引号都是实参），双引号里支持 ``\\"`` 转义；
    - 引号外 ``#`` 起注释、``;`` / ``&`` / ``|`` / ``<`` / ``>`` 是命令边界；
    - ``literal=True``（围栏代码块里）不裁剪任何标点：``check]`` 就是 ``check]``；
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

OLD_CALL = '''            tokens = _split_command_tokens(rest)
'''
NEW_CALL = '''            tokens = _split_command_tokens(rest, literal=fenced)
'''

OLD_LOOP = '''    references: list[CommandRef] = []
    for number, line in enumerate(text.splitlines(), 1):
        for match in _COMMAND_RE.finditer(line):
            # ``{python} -m codist init`` 是统一入口的真实形态，按 ``__main__`` 记。
            module = match.group(1) or "__main__"
            rest = line[match.end():]
            # 行内反引号里的命令到反引号为止：后面的中文是说明，不是参数。
            if "`" in rest:
                rest = rest.split("`", 1)[0]
'''
NEW_LOOP = '''    references: list[CommandRef] = []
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
'''

OLD_PROBLEM = '''    argv = list(reference.args)
    module = reference.module
    forwarded = ""
'''
NEW_PROBLEM = '''    argv = list(reference.args)
    module = reference.module
    forwarded = ""
    if module == "codist.__main__" and argv and argv[0] in ("-h", "--help"):
        # 统一入口的 help 在 parse_args 之前就返回，截获不到 parser 但命令是合法的。
        return ""
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c37_escaped_quote_inside_double_quotes(self) -> None:
        """``--root "a\\" # b"`` 里的 ``\\"`` 不是闭引号（codex r9 P1）。"""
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
        inline = _args("`{python} -m codist.sources check`。")
        self.assertEqual(inline, ("check",))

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


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in (
        (OLD_LEXER, NEW_LEXER),
        (OLD_CALL, NEW_CALL),
        (OLD_LOOP, NEW_LOOP),
        (OLD_PROBLEM, NEW_PROBLEM),
    ):
        assert source.count(old) == 1, f"锚点不唯一：{old[:40]}"
        source = source.replace(old, new)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 13 已应用：围栏/转义/控制符/统一入口 help")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
