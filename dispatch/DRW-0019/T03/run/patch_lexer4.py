"""一次性补丁 14（r10）：词法改成**明确契约 + fail-closed**。

r9/r10 的分歧都来自“doctor 想模拟 shell”。本仓的 skill 命令本来就应该是一行 plain 命令，
所以这里把契约写死并在词法层 fail-closed：

- 代码范围（``` / ~~~ 围栏、任意长度的行内反引号 span）里的 token **原样保留**；
- 引号内原样保留（双引号内只允许 ``\\"`` / ``\\\\`` / ``\\$`` / ``\\``` 四个转义，其余按字面）；
- 引号外出现 ``; & | < > \\`` 或行尾续行 → **判漂移**（doctor 不模拟 shell，命令必须是一行
  plain 命令）；``#`` 在 token 开头仍是注释，其余是普通字符；
- 引号/转义未闭合 → 判漂移（词法错误不能静默补成合法参数）。

``CommandRef`` 因此多一个 ``error`` 字段，``_command_problem`` 见到它就报 SKILL_DRIFT。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

NEW_LEXER = '''#: doctor 不模拟 shell：引号外出现这些字符就判漂移（命令必须是一行 plain 命令）。
_SHELL_META = frozenset(";&|<>\\\\")
#: 双引号内允许的转义（POSIX shell 的子集）。
_QUOTE_ESCAPES = frozenset('"\\\\$`')


def _split_command_tokens(rest: str, *, literal: bool = False) -> tuple[list[str], str]:
    """把一条命令短语切成 argv；返回 ``(tokens, error)``，``error`` 非空即词法不成立。

    ``literal=True``（代码范围里）不做正文标点裁剪；``literal=False``（散文行）才裁。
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
            if token.startswith("#"):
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
            if char not in _QUOTE_ESCAPES:
                return tokens, f"双引号里的转义 \\\\{char} 不在支持范围（doctor 不模拟 shell）"
            buffer.append(char)
            escape = False
            started = True
            continue
        if quote:
            if char == quote:
                quote = ""
            elif char == "\\\\":
                escape = True
            else:
                buffer.append(char)
            continue
        if char == "\\\\":
            return tokens, "命令里有反斜杠转义/续行（doctor 不模拟 shell，命令必须写全一行）"
        if char in ("'", '"'):
            quote = char
            quoted = True
            started = True
            continue
        if char.isspace():
            if not flush():
                return tokens, ""
            continue
        if char in _SHELL_META:
            return tokens, f"命令里有 shell 控制符 {char!r}（doctor 不模拟 shell，命令必须是一行 plain 命令）"
        buffer.append(char)
        started = True
    if quote or escape:
        return tokens, "命令的引号/转义没有闭合（不可判定，不能补成合法参数）"
    flush()
    return tokens, ""
'''

NEW_SKILL = '''def skill_commands(text: str) -> list[CommandRef]:
    """抽出每条 ``{python} -m codist.X`` 的模块与**原始 token**。

    词法只做 Markdown 代码范围识别（````` / ``~~~`` / 任意长度行内反引号）：
    代码范围里的 token 原样保留，散文行才裁正文标点；引号与 shell 语法的边界见
    :func:`_split_command_tokens`（不支持的写法按漂移报告，不静默改写）。
    """
    references: list[CommandRef] = []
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
    return references


def _inline_span_length(line: str, position: int) -> int:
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

OLD_REF = '''    line: int
    module: str
    args: tuple[str, ...] = ()
'''
NEW_REF = '''    line: int
    module: str
    args: tuple[str, ...] = ()
    #: 词法错误（未闭合引号、不支持的 shell 写法）；非空即判漂移。
    error: str = ""
'''

OLD_PROBLEM = '''    argv = list(reference.args)
    module = reference.module
'''
NEW_PROBLEM = '''    if reference.error:
        return f"SKILL_DRIFT：{_join(reference)}：{reference.error}"
    argv = list(reference.args)
    module = reference.module
'''

TEST_REPLACEMENTS = (
    ('''    def test_c41_control_characters_end_the_command(self) -> None:
        """``--check; echo done`` / ``--check>out`` 只有 ``--check`` 交给 CLI（codex r9 P2）。"""
        for command in (
            "{python} -m codist.plan --check; echo done",
            "{python} -m codist.plan --check>out",
            "{python} -m codist.plan --check&&echo done",
        ):
            with self.subTest(command=command):
                self.assertEqual(_args(command)[-1], "--check")
        # ``;`` 之后是另一条命令，不属于这次校验
        self.assertEqual(
            _args("{python} -m codist.plan --check; --frobnicate"), ("--check",)
        )
''',
     '''    def test_c41_shell_control_characters_are_refused(self) -> None:
        """doctor 不模拟 shell：控制符/重定向/续行一律按漂移拒绝（codex r9/r10）。"""
        for command in (
            "{python} -m codist.plan --check; echo done",
            "{python} -m codist.plan --check>out",
            "{python} -m codist.plan --check&&echo done",
            "{python} -m codist.plan --check 2>out",
            "{python} -m codist.plan --check \\\\",
            "```sh\\n{python} -m codist.plan --check\\\\\\n --frobnicate\\n```\\n",
        ):
            with self.subTest(command=command):
                self.assertIn("SKILL_DRIFT", _problem(command))
'''),
    ('''    def test_c37_escaped_quote_inside_double_quotes(self) -> None:
        """双引号里的反斜杠转义不是闭引号（codex r9 P1）。"""
        command = '{python} -m codist.plan --root "a\\\\" # b" --frobnicate'
        self.assertIn("SKILL_DRIFT", _problem(command))
''',
     '''    def test_c37_escaped_quote_inside_double_quotes(self) -> None:
        """双引号里的 ``\\\\"`` 是字面引号；引号外的 ``\\\\#`` 按不支持改写拒绝。"""
        command = '{python} -m codist.plan --root "a\\\\" # b" --frobnicate'
        self.assertIn("SKILL_DRIFT", _problem(command))
        self.assertIn("SKILL_DRIFT", _problem("```sh\\n{python} -m codist.plan \\\\#\\n```\\n"))
        self.assertIn(
            "SKILL_DRIFT", _problem('```sh\\n{python} -m codist.sources "\\\\check"\\n```\\n')
        )
'''),
)

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c42_tilde_fences_and_inline_spans_keep_punctuation(self) -> None:
        """``~~~`` 围栏与任意长度行内 span 都是代码范围（codex r10 P1）。"""
        self.assertIn(
            "SKILL_DRIFT", _problem("~~~sh\\n{python} -m codist.sources check]\\n~~~\\n")
        )
        self.assertIn(
            "SKILL_DRIFT", _problem("`{python} -m codist.sources check]`")
        )
        self.assertIn(
            "SKILL_DRIFT", _problem("``{python} -m codist.sources check]``")
        )
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD_REF) == 1, "CommandRef 锚点不唯一"
    source = source.replace(OLD_REF, NEW_REF)
    assert source.count(OLD_PROBLEM) == 1, "_command_problem 锚点不唯一"
    source = source.replace(OLD_PROBLEM, NEW_PROBLEM)

    start = source.index("def _split_command_tokens(")
    end = source.index("class _ParserCapture:")
    source = source[:start] + NEW_LEXER + "\n\n" + NEW_SKILL + "\n\n" + source[end:]
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    for old, new in TEST_REPLACEMENTS:
        assert text.count(old) == 1, f"测试锚点不唯一：{old[:50]}"
        text = text.replace(old, new)
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 14 已应用：代码范围 + fail-closed 词法")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
