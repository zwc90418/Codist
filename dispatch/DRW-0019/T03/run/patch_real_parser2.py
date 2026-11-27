"""补回被 splice 误删的 skill 清单/词法/抽取部分，并把 check_skills 接到真实 parser。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"

MISSING = '''@dataclass(frozen=True, slots=True)
class SkillReport:
    entries: list[SkillEntry]
    findings: list[dict[str, str]]
    references: int


def _read_skill(path: Path) -> str:
    """skill 是本仓自己的 UTF-8 文本；坏编码按替换读，交给形状检查报。"""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:  # pragma: no cover - 存在性已在 inventory 里判过
        return ""


def skills_inventory(root: str | Path = ".") -> list[SkillEntry]:
    """五片 + 一片路由的清单；顺序固定，不看目录遍历顺序。"""
    base = Path(root)
    rows: list[SkillEntry] = []
    for kind, members in (
        ("slice", SKILL_SLICES),
        ("router", (SKILL_ROUTER,)),
    ):
        for name, title in members:
            path = base / "skills" / name / "SKILL.md"
            exists = path.is_file()
            text = _read_skill(path) if exists else ""
            rows.append(
                SkillEntry(
                    name=name,
                    title=title,
                    kind=kind,
                    path=path,
                    rel=path.relative_to(base).as_posix(),
                    exists=exists,
                    lines=len(text.splitlines()) if exists else 0,
                    text=text,
                )
            )
    return rows


def _strip_token(token: str) -> str:
    return token.strip().rstrip(_SUBCOMMAND_TAIL)


def _split_command_tokens(rest: str) -> list[str]:
    """命令短语的词法分析。

    用非 POSIX 模式保留引号：这样能区分“引号里的 ``#dir``（是值）”与“引号外的 ``#``
    （注释/连接符，命令到此为止）”，也不会把引号内的空格切碎。
    """
    try:
        pieces = shlex.split(rest, posix=False)
    except ValueError:  # 引号不配对：退回空白切分，交给真实 parser 判
        pieces = rest.split()
    tokens: list[str] = []
    for raw in pieces:
        quoted = len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("'", '"')
        if quoted:
            # 引号里是原样的实参：不裁剪标点、不当注释（r8 P1）。
            tokens.append(raw[1:-1])
            continue
        token = _strip_token(raw)
        if not token or token in _STOP_TOKENS or token.startswith("#"):
            break
        tokens.append(token)
    return tokens


def skill_commands(text: str) -> list[CommandRef]:
    """抽出每条 ``{python} -m codist.X`` 的模块与**原始 token**。

    不做 argparse 语义解释：token 原样交给真实 parser 判（r1–r8 的边角分歧都出在
    “手写 argparse 语义”上）。只做两件词法的事：行内反引号截断、引号外的注释/连接符截断。
    """
    references: list[CommandRef] = []
    for number, line in enumerate(text.splitlines(), 1):
        for match in _COMMAND_RE.finditer(line):
            # ``{python} -m codist init`` 是统一入口的真实形态，按 ``__main__`` 记。
            module = match.group(1) or "__main__"
            rest = line[match.end():]
            # 行内反引号里的命令到反引号为止：后面的中文是说明，不是参数。
            if "`" in rest:
                rest = rest.split("`", 1)[0]
            references.append(
                CommandRef(number, f"codist.{module}", tuple(_split_command_tokens(rest)))
            )
    return references
'''

OLD_CHECK = '''    surface = _tool_surface()
    references = 0
    for entry in entries:
        if not entry.exists:
            continue
        for reference in skill_commands(entry.text, surface):
            references += 1
            problem = _command_problem(reference, surface)
            if problem:
                findings.append({
                    "code": "SKILL_DRIFT",
                    "path": entry.rel,
                    "message": f"第 {reference.line} 行：{problem}",
                })
'''
NEW_CHECK = '''    references = 0
    for entry in entries:
        if not entry.exists:
            continue
        for reference in skill_commands(entry.text):
            references += 1
            problem = _command_problem(reference)
            if problem:
                findings.append({
                    "code": "SKILL_DRIFT",
                    "path": entry.rel,
                    "message": f"第 {reference.line} 行：{problem}",
                })
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    anchor = "class _ParserCapture:"
    assert source.count(anchor) == 1
    source = source.replace(anchor, MISSING + "\n\n" + anchor)
    assert source.count(OLD_CHECK) == 1, "check_skills 锚点不唯一"
    source = source.replace(OLD_CHECK, NEW_CHECK)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")
    print("补回 skill 清单/词法/抽取，并把 check_skills 接到真实 parser")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
