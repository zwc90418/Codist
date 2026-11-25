"""python -m codist.supervisor：机器督导 CLI 入口（check-config / run / logs）。"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import agents_config, supervisor_loop

COMMANDS = ("check-config", "run", "logs", "queue", "wait", "intervene")
IMPLEMENTED = ("check-config", "run", "logs")
USAGE = "usage: python -m codist.supervisor {" + ",".join(COMMANDS) + "} ..."


class _ParserError(ValueError):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _ParserError(message)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--project", default="current")


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="python -m codist.supervisor", allow_abbrev=False)
    sub = parser.add_subparsers(dest="command")
    check_config = sub.add_parser("check-config", allow_abbrev=False)
    _add_common(check_config)
    run = sub.add_parser("run", allow_abbrev=False)
    _add_common(run)
    run.add_argument("--max-ticks")
    logs = sub.add_parser("logs", allow_abbrev=False)
    _add_common(logs)
    logs.add_argument("--tail")
    logs.add_argument("--since")
    logs.add_argument("--level")
    return parser


def _parse_positive_int(raw: str | None, path: str) -> int | None:
    if raw is None:
        return None
    if not raw.isascii() or not raw.isdigit():
        raise supervisor_loop.SupervisorLoopError(
            "E_FIELD_OUT_OF_RANGE", path, "expected a positive integer",
        )
    try:
        value = int(raw)
    except ValueError as exc:
        raise supervisor_loop.SupervisorLoopError(
            "E_FIELD_OUT_OF_RANGE", path, "expected a positive integer",
        ) from exc
    if value < 1:
        raise supervisor_loop.SupervisorLoopError(
            "E_FIELD_OUT_OF_RANGE", path, "expected a positive integer",
        )
    return value


class SupervisorCli:
    def __init__(self, argv: Sequence[str] | None = None) -> None:
        self.argv = list(sys.argv[1:] if argv is None else argv)

    def run(self) -> int:
        parser = _parser()
        if not self.argv:
            parser.parse_args([])
            print(USAGE, file=sys.stderr)
            return 2
        command = self.argv[0]
        if command in ("-h", "--help"):
            try:
                parser.parse_args(self.argv)
            except SystemExit as exc:
                return int(exc.code or 0)
            return 0
        if command not in COMMANDS:
            print(f"E_FIELD_OUT_OF_RANGE: /command: unknown subcommand {command!r}", file=sys.stderr)
            return 2
        if command not in IMPLEMENTED:
            print(f"E_FIELD_OUT_OF_RANGE: /command: subcommand {command!r} is not implemented yet", file=sys.stderr)
            return 2
        try:
            args = parser.parse_args(self.argv)
        except _ParserError as exc:
            print(f"E_FIELD_OUT_OF_RANGE: /args: {exc}", file=sys.stderr)
            return 2
        except SystemExit as exc:
            return int(exc.code or 0)
        if command == "check-config":
            return self._check_config(args)
        if command == "run":
            return self._run(args)
        return self._logs(args)

    def _check_config(self, args: argparse.Namespace) -> int:
        try:
            root = agents_config.project_root(args.project, args.root)
            resolved = agents_config.resolve(root)
        except agents_config.ConfigError as exc:
            print(exc, file=sys.stderr)
            return 3 if exc.code == "E_INTERNAL" else 2
        print(json.dumps({
            "ok": True,
            "config_digest": resolved.config_digest,
            "supervisor": resolved.supervisor.view(),
        }, ensure_ascii=False, sort_keys=True))
        return 0

    def _run(self, args: argparse.Namespace) -> int:
        try:
            max_ticks = _parse_positive_int(args.max_ticks, "/max-ticks")
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, root_id):
                resolved = agents_config.resolve(root)
                summary = supervisor_loop.SupervisorLoop(
                    root, resolved.supervisor, expected_root_id=root_id,
                ).run(max_ticks=max_ticks)
        except agents_config.ConfigError as exc:
            print(exc, file=sys.stderr)
            return 3 if exc.code == "E_INTERNAL" else 2
        except supervisor_loop.SupervisorLoopError as exc:
            print(exc, file=sys.stderr)
            return 3 if exc.code == "E_INTERNAL" else 2
        if args.json:
            print(json.dumps({
                "heartbeat_writes": summary.heartbeat_writes,
                "ok": True,
                "stopped_by": summary.stopped_by,
                "ticks": summary.ticks,
            }, ensure_ascii=False, sort_keys=True))
        else:
            print(
                f"ok: ticks={summary.ticks} heartbeat_writes={summary.heartbeat_writes} "
                f"stopped_by={summary.stopped_by}"
            )
        return 0

    def _logs(self, args: argparse.Namespace) -> int:
        try:
            tail = _parse_positive_int(args.tail, "/tail")
            supervisor_loop.validate_log_filters(tail=tail, since=args.since, level=args.level)
            with supervisor_loop.pin_project_root(args.project, args.root) as (root, root_id):
                entries = supervisor_loop.read_ops_logs(
                    root, tail=tail, since=args.since, level=args.level, expected_root_id=root_id,
                )
        except agents_config.ConfigError as exc:
            print(exc, file=sys.stderr)
            return 3 if exc.code == "E_INTERNAL" else 2
        except supervisor_loop.SupervisorLoopError as exc:
            print(exc, file=sys.stderr)
            return 3 if exc.code == "E_INTERNAL" else 2
        if args.json:
            print(json.dumps({
                "count": len(entries),
                "entries": entries,
                "ok": True,
            }, ensure_ascii=False, sort_keys=True))
        else:
            for entry in entries:
                print(json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        return 0


def main(argv: Sequence[str] | None = None) -> int:
    return SupervisorCli(argv).run()


if __name__ == "__main__":
    raise SystemExit(main())
