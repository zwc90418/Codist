"""python -m codist.supervisor：机器督导 CLI 骨架（T01 只实现 check-config）。"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import agents_config

COMMANDS = ("check-config", "run", "logs", "queue", "wait", "intervene")
USAGE = "usage: python -m codist.supervisor {" + ",".join(COMMANDS) + "} ..."


class _ParserError(ValueError):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise _ParserError(message)


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="python -m codist.supervisor", allow_abbrev=False)
    parser.add_argument("command", nargs="?", choices=COMMANDS)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--project", default="current")
    return parser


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
        try:
            args = parser.parse_args(self.argv)
        except _ParserError as exc:
            print(f"E_FIELD_OUT_OF_RANGE: /args: {exc}", file=sys.stderr)
            return 2
        except SystemExit as exc:
            return int(exc.code or 0)
        if command != "check-config":
            print(f"E_FIELD_OUT_OF_RANGE: /command: subcommand {command!r} is not implemented in T01", file=sys.stderr)
            return 2
        return self._check_config(args)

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


def main(argv: Sequence[str] | None = None) -> int:
    return SupervisorCli(argv).run()


if __name__ == "__main__":
    raise SystemExit(main())
