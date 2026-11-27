"""一次性补丁 11（r7）：``--flag=value``、引号内值、``--`` 终止符、``--help`` 缩写。

r7 的四条：
- P1-1 ``--root=.`` 已带值，不再消费下一个 token；
- P1-2 引号内的 ``#dir`` 不是注释、空字符串参数不外溢，注释/连接符只在**未加引号**时算终止；
- P2-1 ``--he`` 是 argparse 对自动 ``--help`` 的唯一缩写，候选集合里要有 ``--help``；
- P2-2 ``--`` 是选项终止符，之后一律按位置参数/子命令处理。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"
TESTS = ROOT / "tests" / "test_skills_inventory.py"

NEW_SKILL = '''def _resolve_flag(flag: str, allowed: dict[str, int]) -> str | None:
    """argparse 的长开关唯一前缀缩写（``--che`` → ``--check``）；歧义/未知返回 ``None``。"""
    if flag in allowed:
        return flag
    if not flag.startswith("--"):
        return None
    matches = [name for name in allowed if name.startswith(flag)]
    return matches[0] if len(matches) == 1 else None


def _split_command_tokens(rest: str) -> list[str]:
    """命令短语的词法分析。

    用非 POSIX 模式保留引号：这样能区分“引号里的 ``#dir``（是值）”与“引号外的 ``#``
    （注释/连接符，命令到此为止）”，也不会把引号内的空格切碎（codex r6 P2 / r7 P1）。
    """
    try:
        pieces = shlex.split(rest, posix=False)
    except ValueError:  # 引号不配对：退回空白切分，交给漂移核对
        pieces = rest.split()
    tokens: list[str] = []
    for raw in pieces:
        quoted = len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("'", '"')
        token = _strip_token(raw[1:-1] if quoted else raw)
        if not quoted:
            if not token or token in _STOP_TOKENS or token.startswith("#"):
                break
        elif not token:
            # 空字符串参数：保留成占位，用来吃掉对应的开关值。
            tokens.append("")
            continue
        if not token:
            continue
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
    - ``--flag=value`` 自带值，不再消费下一个 token；``--`` 之后一律按位置参数；
    - 开关按树里登记的参数个数消费值；``-`` 开头的不当值（缺值就是错）；
    - 短开关不再丢弃（``-h`` 等同 ``--help``，其余照核）；
    - 唯一前缀缩写解析成完整开关名（``--che`` → ``--check``），候选含自动的 ``--help``。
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
            allowed.setdefault("--help", 0)
            path_closed = False
            options_done = False
            index = 0
            while index < len(tokens):
                token = tokens[index]
                index += 1
                if token == "--" and not options_done:
                    options_done = True
                    continue
                if token.startswith("--") and not options_done:
                    flag, separator, _value = token.partition("=")
                    resolved = _resolve_flag(flag, allowed)
                    flags.append(resolved or flag)
                    positions.append(len(path))
                    if separator:
                        # ``--root=.`` 已经带值，不再消费下一个 token（codex r7 P1）。
                        continue
                    remaining = allowed.get(resolved, 0) if resolved else 0
                    while (
                        remaining > 0
                        and index < len(tokens)
                        and not tokens[index].startswith("-")
                    ):
                        index += 1
                        remaining -= 1
                    continue
                if token.startswith("-") and token != "-" and not options_done:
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
                        allowed.setdefault("--help", 0)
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

OLD_LEVELS_A = '''    node = root
    levels: list[dict[str, int]] = [dict(root.flags)]
'''
NEW_LEVELS_A = '''    node = root
    levels: list[dict[str, int]] = [{**root.flags, "--help": 0}]
'''
OLD_LEVELS_B = '''        node = child
        base = levels[-1] if child.inherits else {}
        levels.append({**base, **child.flags})
'''
NEW_LEVELS_B = '''        node = child
        base = levels[-1] if child.inherits else {"--help": 0}
        levels.append({**base, **child.flags})
'''

TEST_ANCHOR = '\n\nif __name__ == "__main__":  # pragma: no cover'
TEST_ADD = '''
    def test_c28_inline_value_does_not_consume_the_next_token(self) -> None:
        """``--root=.`` 自带值；后面的非法子命令不许被吞（codex r7 P1）。"""
        surface = doctor._tool_surface()
        good = doctor.skill_commands("{python} -m codist.sources --root=. check\\n", surface)[0]
        self.assertEqual(good.path, ("check",))
        self.assertEqual(doctor._command_problem(good, surface), "")
        bad = doctor.skill_commands(
            "{python} -m codist.sources --root=. frobnicate check\\n", surface
        )[0]
        self.assertIn("SKILL_DRIFT", doctor._command_problem(bad, surface))

    def test_c29_quoted_values_are_not_comments(self) -> None:
        """引号里的 ``#dir`` 是值；引号外的 ``#`` 才是终止（codex r7 P1）。"""
        surface = doctor._tool_surface()
        good = doctor.skill_commands(
            '{python} -m codist.sources --root "#dir" check\\n', surface
        )[0]
        self.assertEqual(good.path, ("check",))
        self.assertEqual(doctor._command_problem(good, surface), "")
        bad = doctor.skill_commands(
            '{python} -m codist.plan --root "#dir" --frobnicate\\n', surface
        )[0]
        self.assertIn("SKILL_DRIFT", doctor._command_problem(bad, surface))
        commented = doctor.skill_commands(
            "{python} -m codist.plan --check # 说明文字 --frobnicate\\n", surface
        )[0]
        self.assertEqual(commented.flags, ("--check",))

    def test_c30_help_abbreviation_is_supported(self) -> None:
        """``--he`` 是自动 ``--help`` 的唯一缩写（codex r7 P2）。"""
        surface = doctor._tool_surface()
        for command in ("{python} -m codist.plan --he", "{python} -m codist.prd --he"):
            with self.subTest(command=command):
                reference = doctor.skill_commands(command, surface)[0]
                self.assertEqual(doctor._command_problem(reference, surface), "")

    def test_c31_double_dash_ends_options(self) -> None:
        """``--`` 之后一律按位置参数/子命令（codex r7 P2）。"""
        surface = doctor._tool_surface()
        reference = doctor.skill_commands("{python} -m codist.sources -- check\\n", surface)[0]
        self.assertEqual(reference.flags, ())
        self.assertEqual(reference.path, ("check",))
        self.assertEqual(doctor._command_problem(reference, surface), "")
'''


def replace_block(source: str, start: str, end: str, new: str) -> str:
    first = source.index(start)
    last = source.index(end, first)
    return source[:first] + new + "\n" + source[last:]


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    for old, new in ((OLD_LEVELS_A, NEW_LEVELS_A), (OLD_LEVELS_B, NEW_LEVELS_B)):
        assert source.count(old) == 1, f"锚点不唯一：{old[:40]}"
        source = source.replace(old, new)
    source = replace_block(source, "def _resolve_flag(", "class _CommandNode:", NEW_SKILL)
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")

    text = TESTS.read_text(encoding="utf-8")
    assert text.count(TEST_ANCHOR) == 1, "测试末尾锚点不唯一"
    text = text.replace(TEST_ANCHOR, TEST_ADD + TEST_ANCHOR)
    TESTS.write_text(text, encoding="utf-8", newline="\n")
    print("补丁 11 已应用：--flag=value / 引号值 / -- 终止符 / --help 缩写")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
