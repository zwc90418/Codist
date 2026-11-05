"""``codist.impact``：影响面只读状态、确定性 diff 与记录生成（REQ-97 / REQ-98）。

    python -m codist.impact status [--root .] [--now <ISO>] [--json]
    python -m codist.impact diff --base <ARCH 文件> --head <ARCH 文件> [--root .] [--json]
    python -m codist.impact record --prd-rev 19 --arch-rev 4 --base <文件> --head <文件> \
        --level minor --milestones M4,M5 --modules arch_impact,... --summary "…" \
        --rationale "…" --decided-by supervisor --capability-ref "…" --at <ISO> [--write]
    python -m codist.impact check [--root .] [--now <ISO>] [--json]

``status`` 只读：输出当前 ``(prd, arch)`` 对、等级、受影响集合、已走通道、是否 hold。
``record`` 默认只**打印**算出来的记录（``--write`` 才落盘到 ``arch/impacts/``），
``diff_sha256`` 由工具算，不手写。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import arch_impact
from .arch_schema import parse as parse_arch


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()] if value else []


def _load_block(path: Path) -> dict:
    block, findings = parse_arch(path.read_text(encoding="utf-8"))
    if block is None or findings:
        raise SystemExit(f"E_INPUT: {path} 里没有可解析的 codist-arch 机器块")
    return block


def _print(findings: list[dict[str, str]]) -> None:
    for item in findings:
        print(f"{item['code']} {item['path']}: {item['message']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m codist.impact", description="影响面判定")
    sub = parser.add_subparsers(dest="command", required=True)

    status = sub.add_parser("status", help="只读：当前对、等级、受影响集合、通道、hold")
    status.add_argument("--root", default=".")
    status.add_argument("--now", default="")
    status.add_argument("--json", action="store_true")

    diff = sub.add_parser("diff", help="两版 ARCH 的确定性 diff")
    diff.add_argument("--base", required=True)
    diff.add_argument("--head", required=True)
    diff.add_argument("--root", default=".")
    diff.add_argument("--json", action="store_true")

    record = sub.add_parser("record", help="生成（默认只打印）一条 impact@1 记录")
    record.add_argument("--prd-rev", type=int, required=True)
    record.add_argument("--arch-rev", type=int, required=True)
    record.add_argument("--prd-id", default="PRD-0001")
    record.add_argument("--arch-id", default="ARCH-0001")
    record.add_argument("--base", default="")
    record.add_argument("--head", default="")
    record.add_argument("--root", default=".")
    record.add_argument("--level", required=True, choices=arch_impact.LEVELS)
    record.add_argument("--components", default="")
    record.add_argument("--modules", default="")
    record.add_argument("--milestones", default="")
    record.add_argument("--drawings", default="")
    record.add_argument("--summary", required=True)
    record.add_argument("--rationale", required=True)
    record.add_argument("--decided-by", default="supervisor")
    record.add_argument("--capability-ref", default="")
    record.add_argument("--at", required=True)
    record.add_argument("--revision", type=int, default=1)
    record.add_argument("--bootstrap", action="store_true")
    record.add_argument("--revert-of", type=int, default=0)
    record.add_argument("--write", action="store_true")
    record.add_argument("--json", action="store_true")

    check = sub.add_parser("check", help="校验当前对的影响面记录")
    check.add_argument("--root", default=".")
    check.add_argument("--now", default="")
    check.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    root = Path(args.root)

    if args.command == "status":
        document = arch_impact.status(root, now=args.now or None)
        if args.json:
            print(json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True))
            return 0
        pair = document.get("pair")
        if pair is None:
            print("没有可判定的 (prd, arch) 对")
            _print(document["findings"])
            return 2
        print(f"生效点 seq={document['adoption_seq']}")
        print(f"当前对 {arch_impact.pair_key(pair)}：等级 {document['level']}"
              f"{'（自举，不参与阻塞）' if document['bootstrap'] else ''}")
        for key in arch_impact.AFFECTED_KEYS:
            print(f"  affected.{key}: {document['affected'][key] or '—'}")
        print(f"hold={document['hold']}  记录={document['record'] or '（缺，按 major）'}")
        for channel in document["channels"]:
            state = "可用" if channel["available"] else "不可用"
            print(f"  通道{channel['id']} {channel['name']}：{state}（{channel['detail']}）")
        for grant in document["grants"]:
            print(f"  授权 {grant['grant_id']} task={grant['task']} "
                  f"scope={grant['scope']} 到期={grant['expires_at']}")
        _print(document["findings"])
        return 0 if not document["findings"] else 2

    if args.command == "diff":
        base = _load_block(Path(args.base))
        head = _load_block(Path(args.head))
        payload = arch_impact.diff_blocks(base, head,
                                          drawings=arch_impact.drawings_index(root))
        if args.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
            print(f"diff_sha256={arch_impact.diff_digest(payload)}")
        return 0

    if args.command == "check":
        document = arch_impact.status(root, now=args.now or None)
        findings = list(document["findings"])
        value = document.get("pair")
        if isinstance(value, dict):
            from .ledger_store import Ledger
            try:
                events = Ledger(root).verified_events()
            except Exception:  # noqa: BLE001 - 账本读不了时只做纯形状校验
                events = None
            record, _dups = arch_impact.latest_record(root, value)
            if record is not None:
                findings.extend(arch_impact.validate_record(record, value=value))
                findings.extend(arch_impact.validate_against_record(record))
                findings.extend(arch_impact.verify_content(root, record, events))
                findings.extend(arch_impact.verify_revert(root, record, events))
        if args.json:
            print(json.dumps(findings, ensure_ascii=False, indent=2))
        else:
            _print(findings)
            if not findings:
                print(f"记录可用：{document['record']}（等级 {document['level']}）")
        return 0 if not findings else 2

    # record
    base_path, head_path = args.base, args.head
    if base_path and head_path:
        base_block = _load_block(Path(base_path))
        head_block = _load_block(Path(head_path))
        payload = arch_impact.diff_blocks(
            base_block, head_block, drawings=arch_impact.drawings_index(root)
        )
        verified = True
    else:
        from .ledger_store import Ledger
        try:
            events = Ledger(root).verified_events()
        except Exception:  # noqa: BLE001 - 记录生成不在门里跑
            events = None
        previous = arch_impact._previous_registered(events, args.arch_id, args.arch_rev)
        if previous is None:
            previous = arch_impact._previous_revision(root, args.arch_id, args.arch_rev)
        if previous is None:
            print("E_INPUT: 没有上一版可比较；显式给 --base 与 --head", file=sys.stderr)
            return 3
        payload, available = arch_impact.compute_diff(
            root, arch_id=args.arch_id, from_rev=previous, to_rev=args.arch_rev,
            events=events,
        )
        if payload is None:
            print("E_INPUT: 拿不到两版正文（缺快照），用 --base/--head 指定文件", file=sys.stderr)
            return 3
        verified = available
    record = arch_impact.make_record(
        value=arch_impact.pair(args.prd_id, args.prd_rev, args.arch_id, args.arch_rev),
        level=args.level,
        affected={
            "components": _split(args.components),
            "modules": _split(args.modules),
            "milestones": _split(args.milestones),
            "drawings": _split(args.drawings),
        },
        diff=payload,
        summary=args.summary,
        rationale=args.rationale,
        decided_by=args.decided_by,
        at=args.at,
        capability_ref=args.capability_ref or None,
        revision=args.revision,
        bootstrap=args.bootstrap,
        revert_of=args.revert_of or None,
        verified_content=verified,
    )
    findings = arch_impact.validate_record(record) + arch_impact.validate_against_record(record)
    if args.json:
        print(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True))
    if findings:
        _print(findings)
        return 2
    if args.write:
        path = arch_impact.write_record(root, record)
        print(f"已写 {path.as_posix()}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
