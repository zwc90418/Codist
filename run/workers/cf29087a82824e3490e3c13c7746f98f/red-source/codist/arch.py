"""``codist.arch``：ARCH 检查、注册与索引重建入口（DRW-0008/T03；M4.2 升 ``@3``）。

    python -m codist.arch check  arch/ARCH-0001.md [--root .] [--placeholder] [--json]
    python -m codist.arch register arch/ARCH-0001.md [--root .] [--no-placeholder] [--json]
    python -m codist.arch rebuild [--root .] [--dry-run] [--json]

``register`` 先写内容快照再 append 事件；``rebuild`` 只凭事件 + 快照重建
``arch/REGISTRY.json`` 投影，缺快照或哈希不符就拒绝（不猜）。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import arch_clock
from .drawing_codes import DRAWING_CODES, is_blocking


def _print_findings(findings: list[dict[str, str]]) -> None:
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}")
        fix = DRAWING_CODES.get(item["code"])
        if fix is not None:
            print(f"  fix: {fix.fix}")


def _json_rows(findings: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    for item in findings:
        row = dict(item)
        fix = DRAWING_CODES.get(item["code"])
        if fix is not None:
            row["fix"] = fix.fix
        rows.append(row)
    return rows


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
                             help="跳过评审占位门（只给离线夹具用；CLI 默认必须判）")
    rebuild = sub.add_parser("rebuild")
    rebuild.add_argument("--root", default=".")
    rebuild.add_argument("--json", action="store_true")
    rebuild.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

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
        findings, warnings = arch_clock.check_seal(Path(args.root)), []
        if not findings:
            from . import arch_register
            report = arch_register.check_report(
                args.file, args.root, require_review_record=args.placeholder, allow_planned_on_disk=True
            )
            findings, warnings = report["findings"], report["warnings"]
        if args.json:
            print(json.dumps({"findings": _json_rows(findings), "warnings": _json_rows(warnings)},
                             ensure_ascii=False, indent=2))
        else:
            _print_findings(findings + warnings)
        return 0 if not is_blocking(findings) else 2

    from . import arch_register

    result = arch_register.register_file(
        args.file, args.root, require_review_record=not args.no_placeholder
    )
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
