"""账本 CLI：参数、退出码与带码输出。"""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from . import agents_config, clock, ledger_core, ledger_query, ledger_store, ledger_view


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ValueError(message)


def _report(args: argparse.Namespace) -> int:
    """``verify --schema`` / ``--payload-limit`` 的共同出口：只读、不写事件、不重建 HEAD。"""
    ledger = ledger_store.Ledger(args.root)
    # 与 --full 同口径：账本或当前段缺失是 E_LEDGER_MISSING，不是"零事件通过"。
    ledger._require_current()
    events = ledger.events()
    # 按账本顺序逐条判：封套 → payload。第一条坏事件先报，拒绝才点名得出具体字段
    # （REQ-110：封套过了不等于 payload 可核，``--schema`` 也要过形状表）。
    for event in events:
        ledger_core.envelope_report([event])
        ledger_core.payload_report([event])
    report = ledger_core.envelope_report(events)
    line = (
        f"封套 {report['field_count']} 字段 / "
        f"{report['type_count']} 类 / {report['event_count']} 事件"
    )
    if args.payload_limit:
        line += f"；payload 上限 {ledger_core.MAX_PAYLOAD_BYTES} 字节"
    print(line)
    return 0


def _view(args: argparse.Namespace) -> int:
    if args.tier not in tuple(map(str, ledger_view.TIERS)):
        allowed = ",".join(map(str, ledger_view.TIERS))
        print(f"E_FIELD_OUT_OF_RANGE: --tier must be one of {{{allowed}}}", file=sys.stderr)
        return 3
    tier = int(args.tier)
    try:
        view = ledger_view.build_tier(args.root, tier, now=clock.utc_now())
    except agents_config.ConfigError as exc:
        print(exc, file=sys.stderr)
        return 3
    except ledger_view.ViewInputError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 3 if exc.code == "E_FIELD_OUT_OF_RANGE" else 2
    except (OSError, ValueError) as exc:
        print(f"E_LEDGER_VIEW: {exc}", file=sys.stderr)
        return 2
    if view is not None:
        sys.stdout.buffer.write(view)
    return 0


def _query(args: argparse.Namespace) -> int:
    try:
        payload = ledger_query.LedgerQuery(args.root).query_bytes(
            now=clock.utc_now(),
            task=args.task,
            obj=args.object_ref,
            event_type=args.event_type,
            since_seq=args.since_seq,
        )
    except ledger_query.ViewInputError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
        return 3 if exc.code == "E_FIELD_OUT_OF_RANGE" else 2
    except (OSError, ValueError) as exc:
        print(f"E_LEDGER_VIEW: {exc}", file=sys.stderr)
        return 2
    sys.stdout.buffer.write(payload)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _ArgumentParser(prog="python -m codist.ledger")
    subcommands = parser.add_subparsers(dest="command", required=True)
    rotate = subcommands.add_parser("rotate", help="归档当前非空段")
    rotate.add_argument("--force", action="store_true", required=True)
    rotate.add_argument("--root", default=".")
    verify = subcommands.add_parser(
        "verify", help="只读校验：--full 链，--schema 封套，--payload-limit payload 上限"
    )
    modes = verify.add_mutually_exclusive_group(required=True)
    modes.add_argument("--full", action="store_true")
    modes.add_argument("--schema", action="store_true")
    modes.add_argument("--payload-limit", action="store_true")
    verify.add_argument("--root", default=".")
    recover = subcommands.add_parser("recover", help="从完整事件链恢复 HEAD 与缺失的空 current")
    recover.add_argument("--root", default=".")
    view = subcommands.add_parser("view", help="只读投影：L1 当前态，L2 活跃提示，L3 历史摘要，L4 收口清债")
    view.add_argument("--tier", metavar="{1,2,3,4}", required=True, help="常规投影 {1,2,3}；4 仅限 stage=close")
    view.add_argument("--root", default=".")
    query = subcommands.add_parser("query", help="L3 历史只读查询：事件摘要与归档收据路径")
    query.add_argument("--task")
    query.add_argument("--object", dest="object_ref")
    query.add_argument("--type", dest="event_type")
    query.add_argument("--since-seq", dest="since_seq")
    query.add_argument("--root", default=".")
    try:
        args = parser.parse_args(argv)
    except ValueError as exc:
        print(f"E_USAGE: {exc}", file=sys.stderr)
        return 3
    try:
        if args.command == "rotate":
            ledger_store.rotate(args.root, retry_busy=True)
        elif args.command == "recover":
            ledger_store.recover(args.root, retry_busy=True)
        elif args.command == "view":
            return _view(args)
        elif args.command == "query":
            return _query(args)
        elif args.command == "verify" and (args.schema or args.payload_limit):
            return _report(args)
        else:
            ledger_store.verify(args.root)
    except ledger_core.EnvelopeError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except ledger_store.LedgerBusy as exc:
        # 子命令自己不抢锁，但共享的读取面可能被别人持锁；并发冲突要报自己的码。
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except ledger_store.LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    return 0


class LedgerCli:
    """Unified ledger CLI authority symbol (DRW-0026 ledger#LedgerCli)."""

    run = staticmethod(main)


if __name__ == "__main__":
    raise SystemExit(main())
