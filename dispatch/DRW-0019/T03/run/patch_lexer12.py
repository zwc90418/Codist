"""补丁 20（收口）：去掉 Markdown 代码范围解析，改成一条更窄的契约。

契约：skill 里的命令要么单独一行（围栏代码块），要么包在行内反引号里。
``skill_commands`` 只做“取到行内反引号或行尾为止”，token 一律按字面量处理——
不再有 span/fence/转义反引号这些 Markdown 边角（r11–r15 的分歧全出在那里）。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"

NEW_SKILL = '''def skill_commands(text: str) -> list[CommandRef]:
    """抽出每条 ``{python} -m codist.X`` 的模块与**原始 token**。

    契约：skill 里的命令要么单独一行（围栏代码块里），要么包在行内反引号里；
    命令短语取到“行内反引号或行尾”为止，token 一律按字面量处理（不裁正文标点）。
    argparse 语义与 shell 语法边界见 :func:`_split_command_tokens`；
    不支持的写法按漂移报告，不静默改写。
    """
    references: list[CommandRef] = []
    for number, line in enumerate(text.splitlines(), 1):
        for match in _COMMAND_RE.finditer(line):
            module = match.group(1) or "__main__"
            rest = line[match.end():]
            if "`" in rest:
                rest = rest.split("`", 1)[0]
            tokens, error = _split_command_tokens(rest, literal=True)
            references.append(
                CommandRef(number, f"codist.{module}", tuple(tokens), error)
            )
    return references
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    start = source.index("def _code_spans(")
    end = source.index("class _ParserCapture:")
    source = source[:start] + NEW_SKILL + "\n\n" + source[end:]
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")
    print("补丁 20 已应用：去掉 Markdown 代码范围解析")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
