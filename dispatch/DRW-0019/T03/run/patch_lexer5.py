"""一次性补丁 14（只改 doctor）：代码范围识别 + fail-closed 词法。

与 r10 的 6 条对应：转义、双引号转义子集、~~~ 围栏、任意长度行内 span、重定向/控制符、
续行与未闭合引号。策略是**明确契约**：doctor 不模拟 shell；不支持的写法报 SKILL_DRIFT。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"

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
                return tokens, (
                    f"双引号里的转义 \\\\{char} 不在支持范围（doctor 不模拟 shell）"
                )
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
            return tokens, (
                "命令里有反斜杠转义/续行（doctor 不模拟 shell，命令必须写全一行）"
            )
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
            return tokens, (
                f"命令里有 shell 控制符 {char!r}"
                "（doctor 不模拟 shell，命令必须是一行 plain 命令）"
            )
        buffer.append(char)
        started = True
    if quote or escape:
        return tokens, "命令的引号/转义没有闭合（不可判定，不能补成合法参数）"
    flush()
    return tokens, ""
'''

NEW_SKILL = '''def _inline_span_length(line: str, position: int) -> int:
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


def skill_commands(text: str) -> list[CommandRef]:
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
    print("补丁 14（doctor）已应用：代码范围 + fail-closed 词法")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
