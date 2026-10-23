"""账本 CLI：参数、退出码与带码输出。"""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from . import ledger_store


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="python -m codist.ledger")
    subcommands = parser.add_subparsers(dest="command", required=True)
    rotate = subcommands.add_parser("rotate", help="归档当前非空段")
    rotate.add_argument("--force", action="store_true", required=True)
    rotate.add_argument("--root", default=".")
    verify = subcommands.add_parser("verify", help="只读校验全部段与 HEAD")
    verify.add_argument("--full", action="store_true", required=True)
    verify.add_argument("--root", default=".")
    recover = subcommands.add_parser("recover", help="从完整事件链恢复 HEAD 与缺失的空 current")
    recover.add_argument("--root", default=".")
    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        print(f"E_USAGE: {exc}", file=sys.stderr)
        return 3
    try:
        if args.command == "rotate":
            ledger_store.rotate(args.root)
        elif args.command == "recover":
            ledger_store.recover(args.root)
        else:
            ledger_store.verify(args.root)
    except ledger_store.LedgerBusy as exc:
        # 子命令自己不抢锁，但共享的读取面可能被别人持锁；并发冲突要报自己的码。
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except ledger_store.LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
