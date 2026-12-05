"""一次性补丁 10（r6）：短开关、开关出现层级、引号分词、唯一前缀缩写。

r6 的四条：
- P1-1 ``plan -Z`` 漏判 / ``prd -h`` 误拒：短开关不能再被直接丢掉，``-h`` 等同 ``--help``；
- P1-2 ``prd --strict check`` 漏判：开关按**出现时的层级**核对，不再并整条路径；
- P2-1 ``--root "a b" check`` 误拒：命令短语按 shell 引号分词；
- P2-2 ``plan --che`` 误拒：按 argparse 的唯一前缀缩写解析（歧义/未知仍拒）。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

OLD_IMPORT = "import re\nimport sys\n"
NEW_IMPORT = "import re\nimport shlex\nimport sys\n"

OLD_REF = '''    line: int
    module: str
    path: tuple[str, ...] = ()
    flags: tuple[str, ...] = ()
'''
NEW_REF = '''    line: int
    module: str
    path: tuple[str, ...] = ()
    flags: tuple[str, ...] = ()
    #: 每个开关出现时已经走了几层子命令（0 = 还在根解析器上）。空表示“都在最深层”。
    positions: tuple[int, ...] = ()
'''

OLD_NODE_INIT = '''    __slots__ = ("name", "children", "flags", "is_root")

    def __init__(self, name: str) -> None:
        self.name = name
        self.children: dict[str, "_CommandNode"] = {}
        #: 开关 → 它要吃掉几个参数（0 = 布尔开关）。``--help`` 由 argparse 自动加，
        #: 判定时一律允许，不必在这里登记。
        self.flags: dict[str, int] = {}
        self.is_root = False
'''
NEW_NODE_INIT = '''    __slots__ = ("name", "children", "flags", "is_root", "inherits")

    def __init__(self, name: str) -> None:
        self.name = name
        self.children: dict[str, "_CommandNode"] = {}
        #: 开关 → 它要吃掉几个参数（0 = 布尔开关）。``--help`` 由 argparse 自动加，
        #: 判定时一律允许，不必在这里登记。
        self.flags: dict[str, int] = {}
        self.is_root = False
        #: True = 与父级同一个解析器（positional ``command`` 的 choices 形式），
        #: 父级开关在这一层仍然有效；``add_parser`` 出来的子解析器为 False。
        self.inherits = False
'''

OLD_CHOICE = '''                    for choice in _literal_values(keyword.value):
                        if isinstance(choice, str):
                            target.child(choice)
'''
NEW_CHOICE = '''                    for choice in _literal_values(keyword.value):
                        if isinstance(choice, str):
                            # positional command：同一个 parser，父级开关在这一层仍有效。
                            target.child(choice).inherits = True
'''

NEW_SKILL = '''def _resolve_flag(flag: str, allowed: dict[str, int]) -> str | None:
    """argparse 的长开关唯一前缀缩写（``--che`` → ``--check``）；歧义/未知返回 ``None``。"""
    if flag in allowed:
        return flag
    if not flag.startswith("--"):
        return None
    matches = [name for name in allowed if name.startswith(flag)]
    return matches[0] if len(matches) == 1 else None


def _split_command_tokens(rest: str) -> list[str]:
    """命令短语按 shell 语义分词：引号内的空格属于同一个参数（codex r6 P2）。"""
    try:
        pieces = shlex.split(rest, posix=True)
    except ValueError:  # 引号不配对：退回空白切分，交给漂移核对
        pieces = rest.split()
    tokens: list[str] = []
    for raw in pieces:
        token = _strip_token(raw)
        if not token or token in _STOP_TOKENS or token.startswith("#"):
            break
        tokens.append(token)
    return tokens


def skill_commands(
    text: str,
    surface: dict[str, "_CommandNode"] | None = None,
) -> list[CommandRef]:
    """抽出 skill 正文里每条 ``{python} -m codist.X`` 的模块 / 子命令路径 / 开关。

    解析规则（都与真实 argparse 对齐）：

    - 开关**整行扫完**：参数值之后的 ``--flag`` 也要核对；
    - 子命令按已知命令树贪心解析，所以 ``drawing registry rebuild`` 是多级路径；
    - 开关按树里登记的参数个数消费值；``-`` 开头的不当值（缺值就是错）；
    - 短开关不再丢弃（``-h`` 等同 ``--help``，其余照核）；
    - 唯一前缀缩写解析成完整开关名（``--che`` → ``--check``）。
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
            tokens = _split_command_tokens(rest)
            node = (surface or {}).get(f"codist.{module}")
            path: list[str] = []
            flags: list[str] = []
            positions: list[int] = []
            allowed: dict[str, int] = dict(node.flags) if node is not None else {}
            path_closed = False
            index = 0
            while index < len(tokens):
                token = tokens[index]
                index += 1
                if token.startswith("--"):
                    flag = token.split("=", 1)[0]
                    resolved = _resolve_flag(flag, allowed)
                    flags.append(resolved or flag)
                    positions.append(len(path))
                    remaining = allowed.get(resolved, 0) if resolved else 0
                    while (
                        remaining > 0
                        and index < len(tokens)
                        and not tokens[index].startswith("-")
                    ):
                        index += 1
                        remaining -= 1
                    continue
                if token.startswith("-"):
                    # 短开关：``-h`` 是 argparse 自动加的 help，其余照样核对。
                    flags.append(token)
                    positions.append(len(path))
                    continue
                if path_closed:
                    continue
                if node is not None and node.children:
                    child = node.children.get(token)
                    path.append(token)
                    node = child  # 未知的一段也记下来，交给漂移核对报
                    if child is not None:
                        allowed = (
                            {**allowed, **child.flags}
                            if child.inherits
                            else dict(child.flags)
                        )
                    continue
                if node is None and not path and not flags:
                    path.append(token)
                path_closed = True
            references.append(
                CommandRef(
                    number,
                    f"codist.{module}",
                    tuple(path),
                    tuple(flags),
                    tuple(positions),
                )
            )
    return references
'''

NEW_PROBLEM = '''def _command_problem(reference: CommandRef, surface: dict[str, _CommandNode]) -> str:
    """一条引用与工具命令树的差异；空串即被支持。

    开关按**出现时的层级**核对：父解析器的开关不能出现在子命令之后，
    子解析器的开关也不能出现在子命令之前（``prd --strict check`` 是错的）。
    """
    root = surface.get(reference.module)
    if root is None:
        return (
            f"SKILL_DRIFT：{reference.module} 不是工具模块（skill 指向不存在的命令）"
        )
    node = root
    levels: list[dict[str, int]] = [dict(root.flags)]
    for part in reference.path:
        child = node.children.get(part)
        if child is None:
            where = node.name or reference.module
            return (
                f"SKILL_DRIFT：{where} 不支持子命令 {part!r}"
                f"（支持：{', '.join(sorted(node.children)) or '无'}）"
            )
        node = child
        base = levels[-1] if child.inherits else {}
        levels.append({**base, **child.flags})
    help_flags = {"--help", "-h"}
    # argparse 的 help 在任何一层都能直接退 0：路径合法且带 help 时允许停在父层；
    # 路径本身非法（未知子命令）仍在上面的循环里被拒。
    if node.children and not (set(reference.flags) & help_flags):
        return (
            f"SKILL_DRIFT：{reference.module} {' '.join(reference.path)} 需要子命令"
            f"（支持：{', '.join(sorted(node.children))}）"
        )
    positions = reference.positions or tuple([len(levels) - 1] * len(reference.flags))
    for index, flag in enumerate(reference.flags):
        if flag in help_flags:
            continue
        level = positions[index] if index < len(positions) else len(levels) - 1
        allowed = levels[min(max(level, 0), len(levels) - 1)]
        if _resolve_flag(flag, allowed) is None:
            where = " ".join((reference.module, *reference.path))
            return (
                f"SKILL_DRIFT：{where} 不支持开关 {flag}"
                "（skill 写的命令工具不认，agent 会绕过去继续往下走）"
            )
    return ""
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c24_short_flags_are_checked_and_h_is_help(self) -> None:
        """``-Z`` 是非法开关；``-h`` 等同 ``--help``（codex r6 P1）。"""
        surface = doctor._tool_surface()
        for command in ("{python} -m codist.plan -Z", "{python} -m codist.sources check -Z"):
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                self.assertIn(
                    "SKILL_DRIFT", doctor._command_problem(reference, surface)
                )
        for command in ("{python} -m codist.prd -h", "{python} -m codist.drawing registry -h"):
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                self.assertEqual(doctor._command_problem(reference, surface), "")

    def test_c25_flag_level_must_match_its_parser(self) -> None:
        """``prd --strict check`` 把子命令开关放到父层，是漏判点（codex r6 P1）。"""
        surface = doctor._tool_surface()
        wrong = doctor.skill_commands(
            "{python} -m codist.prd --strict check prd/PRD-0001.md", surface
        )[0]
        self.assertIn("SKILL_DRIFT", doctor._command_problem(wrong, surface))
        right = doctor.skill_commands(
            "{python} -m codist.prd check prd/PRD-0001.md --strict", surface
        )[0]
        self.assertEqual(doctor._command_problem(right, surface), "")

    def test_c26_quoted_argument_is_one_token(self) -> None:
        """``--root "a b"`` 是一个参数，不许把 ``b"`` 当子命令（codex r6 P2）。"""
        surface = doctor._tool_surface()
        reference = doctor.skill_commands(
            '{python} -m codist.sources --root "a b" check\\n', surface
        )[0]
        self.assertEqual(reference.path, ("check",))
        self.assertEqual(reference.flags, ("--root",))
        self.assertEqual(doctor._command_problem(reference, surface), "")

    def test_c27_unique_prefix_abbreviation_follows_argparse(self) -> None:
        """唯一前缀被 argparse 接受；歧义前缀仍拒（codex r6 P2）。"""
        surface = doctor._tool_surface()
        for command in (
            "{python} -m codist.plan --che",
            "{python} -m codist.sources --roo . check",
        ):
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                self.assertEqual(doctor._command_problem(reference, surface), "")
        ambiguous = doctor.skill_commands(
            "{python} -m codist.sources --p . check", surface
        )[0]
        self.assertIn("SKILL_DRIFT", doctor._command_problem(ambiguous, surface))
'''


def replace_block(source: str, start: str, end: str, new: str) -> str:
    first = source.index(start)
    last = source.index(end, first)
    return source[:first] + new + "\n\n" + source[last:]


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in (
        (OLD_IMPORT, NEW_IMPORT),
        (OLD_REF, NEW_REF),
        (OLD_NODE_INIT, NEW_NODE_INIT),
        (OLD_CHOICE, NEW_CHOICE),
    ):
        assert source.count(old) == 1, f"锚点不唯一：{old[:40]}"
        source = source.replace(old, new)
    source = replace_block(source, "def skill_commands(", "class _CommandNode:", NEW_SKILL)
    source = replace_block(source, "def _command_problem(", "def _contract_offenders(", NEW_PROBLEM)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 10 已应用：短开关 / 层级 / 引号 / 前缀缩写")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
