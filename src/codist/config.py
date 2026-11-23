"""Read, write, validate, and probe the unified agent configuration."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from . import agents_config, channel_probe, review_channel
from .canonical import content_hash


def _project_root(project: str, root: Path | None) -> Path:
    if project != "current" or root is not None:
        explicit = Path(project) if project != "current" else root
        if explicit.is_dir():
            return explicit.resolve()
        raise agents_config.ConfigError("E_FIELD_OUT_OF_RANGE", "/project", "expected an existing project directory")
    start = Path.cwd().resolve()
    global_directory = agents_config.global_path().parent.resolve()
    for candidate in (start, *start.parents):
        marker = candidate / ".codist"
        if (candidate / ".git").exists() or (marker.is_dir() and marker.resolve() != global_directory):
            return candidate
    raise agents_config.ConfigError("E_FIELD_MISSING", "/project", "project root not found; pass --root")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m codist.config")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("read", "show the effective configuration (without command arguments)"),
        ("write", "replace one agents.json layer with a JSON object from stdin"),
        ("validate", "validate the effective configuration without writing"),
        ("probe", "probe groups until the first available configured channel"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--project", default="current", help="current project or an explicit project directory")
        command.add_argument("--root", type=Path, help="explicit root for current when running outside a project")
        if name == "write":
            command.add_argument("--scope", choices=("global", "project"), default="project")
        if name == "probe":
            command.add_argument("--review", choices=agents_config.REVIEW_TYPES, default="code")
            command.add_argument("--worker", choices=agents_config.WORKER_TYPES)
    return parser


def _read_view(resolved: agents_config.ResolvedConfig) -> dict:
    def visible_roles(roles):
        return {
            role: [dict(resolved.receipt(group)["actual"], project=group["project"],
                        timeout_s=group["timeout_s"], priority=group["priority"]) for group in groups]
            for role, groups in roles.items()
        }

    return {
        "review": visible_roles(resolved.review), "worker": visible_roles(resolved.worker),
        "max_self_review_rounds": resolved.max_self_review_rounds,
    }


def _probe_transport(group: channel_probe.Group) -> object:
    if "legacy_probe" in group:
        return review_channel.default_transport(
            {"kind": group["channel"], "probe": dict(group["legacy_probe"])}, timeout_s=group["timeout_s"],
        )
    if group["channel"] == "fake":
        return {"ok": True, "latency_ms": 0}
    return channel_probe.default_transport(group)


def _probe(resolved: agents_config.ResolvedConfig, args: argparse.Namespace, transport: channel_probe.Transport) -> dict:
    groups = resolved.worker[args.worker] if args.worker else resolved.review[args.review]
    if not groups:
        raise agents_config.ConfigError("E_FIELD_MISSING", "/probe", "no configured groups")
    result = channel_probe.probe_serial(groups, transport, identify=lambda group: content_hash(resolved.receipt(group)))
    if result.actual_index is None:
        raise agents_config.ConfigError("E_FIELD_OUT_OF_RANGE", "/probe", "no channel available")
    return resolved.receipt(result.groups[result.actual_index])


def main(argv: Sequence[str] | None = None, *, transport: channel_probe.Transport = _probe_transport) -> int:
    args = _parser().parse_args(argv)
    try:
        root = _project_root(args.project, args.root)
        if args.command == "write":
            resolved = agents_config.write(root, args.scope, agents_config.parse(sys.stdin.read()))
        else:
            resolved = agents_config.resolve(root)
        output = {"ok": True, "config_digest": resolved.config_digest}
        if args.command == "read":
            output.update(_read_view(resolved))
        elif args.command == "probe":
            output.update(_probe(resolved, args, transport))
    except agents_config.ConfigError as exc:
        print(exc, file=sys.stderr)
        return 3 if exc.code == "E_INTERNAL" or isinstance(exc, agents_config.ConfigWriteConflict) else 2
    print(json.dumps(output, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
