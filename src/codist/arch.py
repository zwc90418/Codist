"""``codist.arch``：ARCH 检查、注册与索引重建入口（DRW-0008/T03；M4.2 升 ``@3``）。

    python -m codist.arch check  arch/ARCH-0001.md [--root .] [--placeholder] [--json]
    python -m codist.arch headroom [--root .] [--json]
    python -m codist.arch register arch/ARCH-0001.md [--root .] [--no-placeholder] [--json]
    python -m codist.arch rebuild [--root .] [--dry-run] [--json]

``register`` 先写内容快照再 append 事件；``rebuild`` 只凭事件 + 快照重建
``arch/REGISTRY.json`` 投影，缺快照或哈希不符就拒绝（不猜）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import arch_clock
from .drawing_codes import DRAWING_CODES, is_blocking


def _print_findings(findings: list[dict[str, str]]) -> None:
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}")
        code = DRAWING_CODES.get(item["code"])
        fix = item.get("fix") or (code.fix if code is not None else None)
        if fix:
            print(f"  fix: {fix}")


def _json_rows(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    for item in findings:
        row = dict(item)
        fix = DRAWING_CODES.get(item["code"])
        if fix is not None:
            row.setdefault("fix", fix.fix)
        rows.append(row)
    return rows


def _config_finding(exc: Exception) -> dict[str, str]:
    fix = getattr(exc, "fix", "repair .codist/agents.json and its source or baseline inputs, or omit arch")
    return {"code": "E_CONFIG", "severity": "block", "path": ".codist/agents.json",
            "message": str(exc).removesuffix(f"; fix: {fix}"), "fix": fix}


def _check(file: str, root: Path, *, placeholder: bool, as_json: bool) -> int:
    findings, warnings, summary = arch_clock.check_seal(root), [], {}
    if not findings:
        from . import arch_headroom, arch_register, ratchet_inputs

        try:
            limit = ratchet_inputs.effective_line_limit(root)
        except (OSError, RuntimeError, ValueError) as exc:
            findings = [_config_finding(exc)]
        else:
            summary = {"arch.line_limit": limit}
            with arch_headroom.check_line_limit(limit):
                report = arch_register.check_report(file, root, require_review_record=placeholder,
                                                    allow_planned_on_disk=True)
            findings, warnings = report["findings"], report["warnings"]
    if as_json:
        print(json.dumps({"findings": _json_rows(findings), "warnings": _json_rows(warnings), **summary},
                         ensure_ascii=False, indent=2))
    else:
        _print_findings(findings)
        if summary:
            print(f"arch.line_limit: {summary['arch.line_limit']}")
        _print_findings(warnings)
    return 2 if is_blocking(findings) else 0


def _headroom(root: Path, *, as_json: bool) -> int:
    """Report approved growth remaining separately from default request headroom."""
    from . import arch_headroom, clock, ratchet_inputs

    try:
        events = ratchet_inputs.VerifiedLedgerReader(root).verified_events()
        limit, baseline = ratchet_inputs.line_limit_context(root, events=events)
        shared, by_file = arch_headroom.allocation_event_groups(events)
        now = clock.utc_now()
        files = []
        for path in ratchet_inputs.source_paths(root):
            lines = len(ratchet_inputs.read_text(path).splitlines())
            file = path.relative_to(root).as_posix()
            row = {"file": file, "lines": lines}
            allocation = None
            if candidates := by_file.get(file):
                pinned = baseline.get(file)
                anchor = pinned["lines"] if arch_headroom.valid_baseline_row(pinned) else arch_headroom.LINE_LIMIT
                allocation = arch_headroom.pick_allocation(
                    shared + candidates, file, now, limit=limit, measured=lines, anchor=anchor,
                )
            if lines > limit or allocation is not None:
                row["remaining"] = max(0, allocation["to"] - lines) if allocation is not None else 0
                row["default_remaining"] = arch_headroom.headroom(limit, lines)
            files.append(row)
    except (OSError, RuntimeError, ValueError) as exc:
        findings = [_config_finding(exc)]
        if as_json:
            print(json.dumps({"findings": _json_rows(findings)}, ensure_ascii=False, indent=2))
        else:
            _print_findings(findings)
        return 2
    if as_json:
        print(json.dumps({"arch.line_limit": limit, "files": files}, ensure_ascii=False, indent=2))
    else:
        print(f"arch.line_limit: {limit}")
        for row in files:
            remaining = (f" (remaining: {row['remaining']}, default_remaining: {row['default_remaining']})"
                         if "remaining" in row else "")
            print(f"{row['file']}: {row['lines']}{remaining}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.arch")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "register"):
        cmd = sub.add_parser(name)
        cmd.add_argument("file")
        cmd.add_argument("--root", default=".")
        cmd.add_argument("--json", action="store_true")
        if name == "check":
            cmd.add_argument("--placeholder", action="store_true",
                             help="同时判评审占位（注册门会判，单独 check 默认不判）")
        else:
            cmd.add_argument("--no-placeholder", action="store_true",
                             help="仅供生效前的离线夹具；文档评审生效后拒绝此选项")
    for name in ("headroom", "rebuild"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--root", default=".")
        cmd.add_argument("--json", action="store_true")
        if name == "rebuild":
            cmd.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    if args.command == "headroom":
        return _headroom(Path(args.root), as_json=args.json)

    if args.command == "rebuild":
        from . import arch_register

        result = arch_register.rebuild_file(args.root, dry_run=args.dry_run)
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif not result["ok"]:
            _print_findings(result["findings"])
        else:
            registry = result["registry"] or {}
            mode = "dry-run" if args.dry_run else ("已写" if result["written"] else "未写")
            print(f"{mode} arch/REGISTRY.json：{len(registry.get('archs') or [])} 个 revision，"
                  f"{len(registry.get('orphans') or [])} 个孤儿快照（不删）")
        return 0 if result["ok"] else 2

    if args.command == "check":
        return _check(args.file, Path(args.root), placeholder=args.placeholder, as_json=args.json)

    from . import arch_register
    from .ledger_store import LedgerBusy

    try:
        result = arch_register.register_file(
            args.file, args.root, require_review_record=not args.no_placeholder
        )
    except LedgerBusy as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 4
    if args.json:
        print(arch_register.dump(result))
    elif not result["ok"]:
        _print_findings(result["findings"])
    else:
        state = "已存在" if result.get("already") else "已注册"
        print(f"{state} {result['arch_id']} rev{result['revision']} "
              f"hash={result['arch_hash']} seq={result['event_seq']}")
        snapshot = result.get("snapshot") or {}
        print(f"快照 {snapshot.get('path')} sha256={snapshot.get('sha256')}")
        _print_findings(result.get("findings") or [])
    if not args.json:
        _print_findings(result["warnings"])
    return 0 if result["ok"] else 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
