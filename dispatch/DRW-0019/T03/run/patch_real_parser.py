"""把 doctor 的 skill 漂移判据从“静态重建 argparse”换成“用真实 parser 判”。

r8 的 3 条 P1 + 2 条 P2 都出在“手写 argparse 语义”的边角（引号内联值、引号里的标点、
``--`` 跨子解析器、负数参数、``--check=true``/缺值）。这些本来就该由 argparse 自己判：

    把目标 CLI 的 main(argv) 跑到 parse_args 那一刻，截获它构造的 parser，
    再用这个 parser 对 skill 里的 argv 做 parse_known_args。

本补丁替换 ``CommandRef`` 的形状与整个静态命令树（``_CommandNode`` / ``_SubParsers`` /
``_SurfaceBuilder`` / ``_resolve_flag`` / ``_tool_surface`` / ``_command_problem``）。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
DOCTOR = ROOT / "src" / "codist" / "doctor.py"

OLD_IMPORTS = '''import argparse
import ast
import importlib
import json
import os
import re
import shlex
import sys
'''
NEW_IMPORTS = '''import argparse
import contextlib
import importlib
import io
import json
import os
import re
import shlex
import sys
'''

NEW_REF = '''@dataclass(frozen=True, slots=True)
class CommandRef:
    """skill 正文里的一条 ``{python} -m codist.X`` 引用（``args`` 是模块后的原始 token）。"""

    line: int
    module: str
    args: tuple[str, ...] = ()
'''

NEW_BLOCK = '''class _ParserCapture:
    """把目标 CLI 的 ``main`` 跑到 ``parse_args`` 那一刻，截获它构造出来的 parser。

    这样漂移判据用的是**工具自己的 argparse 对象**：未知开关、缺值、非法子命令、
    ``--flag=value``、``--``、唯一前缀缩写、``-h/--help``、负数参数都由 argparse 判，
    不再由 doctor 重写一套语义（r1–r8 的边角分歧都出在那套重写上）。
    """

    def __init__(self) -> None:
        self.parser: argparse.ArgumentParser | None = None

    def __enter__(self) -> "_ParserCapture":
        self._original = argparse.ArgumentParser.parse_args
        capture = self

        def fake(parser_self, args=None, namespace=None):  # noqa: ANN001 - 对齐 argparse
            capture.parser = parser_self
            raise SystemExit(0)

        argparse.ArgumentParser.parse_args = fake
        return self

    def __exit__(self, *exc: object) -> None:
        argparse.ArgumentParser.parse_args = self._original


def _capture_parser(
    module_name: str, argv: list[str]
) -> argparse.ArgumentParser | None:
    """跑 ``module.main(argv)`` 到构造完 parser 为止；拿不到就返回 ``None``。

    ``main`` 在 ``parse_args`` 之前的语句会真的执行（本仓各 CLI 都只做常量与本地准备），
    但解析一发生就抛 ``SystemExit`` 中止，业务逻辑一行都不会跑；stdout/stderr 也收走。
    """
    try:
        module = importlib.import_module(module_name)
    except Exception:  # noqa: BLE001 - 不存在的模块就是漂移，不抛给调用方
        return None
    main = getattr(module, "main", None)
    if not callable(main):
        return None
    with _ParserCapture() as capture:
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            try:
                main(argv)
            except SystemExit:
                pass
            except Exception:  # noqa: BLE001 - 建 parser 前的异常同样按“判不了”处理
                pass
    return capture.parser


def _join(reference: "CommandRef") -> str:
    return " ".join((reference.module, *reference.args))


def _command_problem(reference: "CommandRef") -> str:
    """一条引用与真实 CLI 的差异；空串即被支持。"""
    argv = list(reference.args)
    module = reference.module
    forwarded = ""
    if module == "codist.__main__":
        if not argv:
            return f"SKILL_DRIFT：{_join(reference)} 缺子命令"
        forwarded = argv[0]
        parser = _capture_parser(module, [forwarded, *argv[1:]])
        rest = argv[1:]
    else:
        parser = _capture_parser(module, argv)
        rest = argv
    if parser is None:
        return (
            f"SKILL_DRIFT：{module} 不是工具模块或没有可截获的解析器"
            "（skill 指向不存在的命令）"
        )
    sink = io.StringIO()
    with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        try:
            _known, extras = parser.parse_known_args(rest)
        except SystemExit as exc:
            if exc.code in (0, None):
                # ``-h`` / ``--help``：argparse 在任何一层都直接退 0。
                return ""
            return (
                f"SKILL_DRIFT：{_join(reference)} 被真实 CLI 拒绝（exit {exc.code}）"
            )
        except Exception as exc:  # noqa: BLE001 - argparse 的用法错误也走这里
            return (
                f"SKILL_DRIFT：{_join(reference)} 被真实 CLI 拒绝"
                f"（{type(exc).__name__}: {exc}）"
            )
    if extras:
        return (
            f"SKILL_DRIFT：{_join(reference)} 有真实 CLI 不认的参数："
            f"{' '.join(str(item) for item in extras)}"
            "（skill 写的命令工具不认，agent 会绕过去继续往下走）"
        )
    return ""
'''


def main() -> int:
    source = DOCTOR.read_text(encoding="utf-8")
    assert source.count(OLD_IMPORTS) == 1, "imports 锚点不唯一"
    source = source.replace(OLD_IMPORTS, NEW_IMPORTS)

    start = source.index("@dataclass(frozen=True, slots=True)\nclass CommandRef:")
    end = source.index("class _CommandNode:")
    ref_block = source[start:end]
    assert "positions" in ref_block, "CommandRef 锚点不对"
    source = source[:start] + NEW_REF + "\n\n" + source[end:]

    start = source.index("class _CommandNode:")
    end = source.index("def _contract_offenders(")
    source = source[:start] + NEW_BLOCK + "\n\n" + source[end:]
    DOCTOR.write_text(source, encoding="utf-8", newline="\n")
    print("doctor.py：漂移判据已换成真实 parser 截获")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
