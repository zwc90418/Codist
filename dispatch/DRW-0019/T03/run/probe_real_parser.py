"""原型：用**真实 argparse** 判 skill 命令（不重写 argparse 语义）。

做法：把目标 CLI 的 ``main(argv)`` 跑到 ``parse_args`` 那一刻，截获它构造出来的 parser；
之后用这个 parser 对 skill 里写的 argv 做 ``parse_known_args``——
未知开关、缺值、非法子命令、``--flag=value``、``--``、缩写、``-h`` 全由 argparse 自己判。

本脚本只验证可行性（读命令表、打印判断），不改仓库。
"""

from __future__ import annotations

import argparse
import contextlib
import importlib
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "src"))

from codist import doctor  # noqa: E402


class _Capture:
    def __init__(self) -> None:
        self.parser: argparse.ArgumentParser | None = None
        self._started = False

    def __enter__(self) -> "_Capture":
        self._original = argparse.ArgumentParser.parse_args
        capture = self

        def fake(parser_self, args=None, namespace=None):  # noqa: ANN001
            capture.parser = parser_self
            raise SystemExit(0)

        argparse.ArgumentParser.parse_args = fake
        return self

    def __exit__(self, *exc) -> None:
        argparse.ArgumentParser.parse_args = self._original


def capture_parser(module_name: str, argv: list[str]) -> argparse.ArgumentParser | None:
    module = importlib.import_module(module_name)
    with _Capture() as capture:
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
            try:
                module.main(argv)
            except SystemExit:
                pass
            except Exception:  # noqa: BLE001 - 建 parser 前的任何异常都不该炸探针
                pass
        return capture.parser


def judge(module_name: str, argv: list[str]) -> str:
    parser = capture_parser(module_name, argv)
    if parser is None:
        return f"无法截获 {module_name} 的 parser"
    sink = io.StringIO()
    with contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        try:
            known, extras = parser.parse_known_args(argv)
        except SystemExit as exc:
            return f"argparse 拒绝（exit {exc.code}）"
        except Exception as exc:  # noqa: BLE001
            return f"argparse 拒绝（{type(exc).__name__}: {exc}）"
    if extras:
        return f"argparse 不认：{extras}"
    return ""


CASES = (
    ("codist.sources", ["--root", ".", "check"]),
    ("codist.sources", ["--root", "check", "frobnicate"]),
    ("codist.sources", ["--root=.", "check"]),
    ("codist.sources", ["--root", "-1", "check"]),
    ("codist.sources", ["check)"]),
    ("codist.sources", ['--root="a b"', "check"]),
    ("codist.plan", ["--check=true"]),
    ("codist.plan", ["--root"]),
    ("codist.plan", ["--he"]),
    ("codist.prd", ["--strict", "check", "prd/PRD-0001.md"]),
    ("codist.prd", ["check", "prd/PRD-0001.md", "--strict"]),
    ("codist.prd", ["--", "check", "prd/PRD-0001.md", "--frobnicate"]),
    ("codist.drawing", ["registry", "rebuild", "--check"]),
    ("codist.drawing", ["registry", "frobnicate"]),
    ("codist.arch", ["check", "arch/ARCH-0001.md", "--placeholder"]),
    ("codist.arch", ["register", "arch/ARCH-0001.md", "--placeholder"]),
)


def main() -> int:
    for module, argv in CASES:
        print(f"{module} {argv} -> {judge(module, argv) or 'ok'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
