"""``{python} -m codist.flow``：施工流程的 CLI 入口。

用法与退出码::

    {python} -m codist.flow check --dead-ends [--json]            # AC-10
    {python} -m codist.flow check --ladder   [--json]             # AC-12
    {python} -m codist.flow dispatch --once --root <root> [--spec <path>]   # AC-14
    {python} -m codist.flow note post --affects-current --root <root>      # AC-15
    {python} -m codist.flow note poll --once --root <root> [--json]        # AC-15

- ``check``：退出 0 通过；退出 2 发现问题或参数不合法（``E_USAGE``）。只读，
  不加载账本模块，不写盘。
- ``dispatch``：退出 0 正常返回（含幂等跳过），退出 1 派工失败（事件已记录、
  失败档位已落 payload），退出 2 用法错误/规格错误/幂等冲突（不写事件）。
- ``note``：退出 0 发布/轮询/接手成功，退出 2 输入或 IO 拒绝。

本文件只做 argparse、退出码与人类可读输出；判定与编排在 :mod:`codist.flow_model`、
:mod:`codist.dispatch`、:mod:`codist.note`。
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Sequence

from . import flow_model

SCHEMA = "codist/flow-check@1"
NOTE_POLL_SCHEMA = "codist/note-poll@1"


class _Parser(argparse.ArgumentParser):
    """参数错误不打印 argparse 自带 usage，统一成 ``E_USAGE`` + 退出 2。"""

    def error(self, message: str) -> None:  # pragma: no cover - argparse 回调
        raise ValueError(message)


def check_dead_ends(*, model: Any = flow_model) -> tuple[Any, ...]:
    """AC-10 的判定：状态机没有死路；显式经过 ``states()`` 再喂给 ``dead_ends()``。"""
    states = tuple(model.states())
    return tuple(model.dead_ends(state_table=states))


def check_ladder(*, model: Any = flow_model) -> tuple[Any, ...]:
    """AC-12 的判定：显式走 ``ladder()`` / ``blocked_codes()`` 后复核四档。"""
    ladder = tuple(model.ladder())
    tiers = tuple(model.tiers())
    codes = tuple(model.blocked_codes())
    return tuple(model.ladder_issues(cases=ladder, tier_table=tiers, codes=codes))


def _issues_payload(issues: Sequence[Any]) -> list[dict[str, str]]:
    return [{"code": str(issue.code), "detail": str(issue.detail)} for issue in issues]


def _dead_ends_payload(issues: Sequence[Any]) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "check": "dead-ends",
        "ok": not issues,
        "issues": _issues_payload(issues),
    }


def _ladder_payload(issues: Sequence[Any], model: Any) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "check": "ladder",
        "ok": not issues,
        "issues": _issues_payload(issues),
        "tiers": [
            {
                "level": int(tier.level),
                "name": str(tier.name),
                "produces_blocked": bool(tier.produces_blocked),
            }
            for tier in model.tiers()
        ],
        "blocked_codes": sorted(str(code) for code in model.blocked_codes()),
        "task_blocked_codes": sorted(str(code) for code in model.TASK_BLOCKED_CODES),
    }


def _reconfigure(stream: Any) -> None:
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="{python} -m codist.flow",
        description="施工流程入口：只读检查、一次派工与 note/inbox。",
    )
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)
    check = commands.add_parser(
        "check",
        help="只读检查状态机出口（--dead-ends）或失败阶梯（--ladder）",
        description="只读检查；不读写账本，不写盘。",
    )
    group = check.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--dead-ends",
        action="store_true",
        dest="dead_ends",
        help="检查六个非终态各有合法出口（AC-10）",
    )
    group.add_argument(
        "--ladder",
        action="store_true",
        help="检查失败四档、8 个 blocked 码闭集与依赖门槛（AC-12）",
    )
    check.add_argument("--json", action="store_true", help="输出机器可读 JSON")

    dispatch = commands.add_parser(
        "dispatch",
        help="跑一次派工并把 dispatch.requested/ended 成对写进账本",
        description="一次派工=一对事件；重复的 dispatch_id 幂等跳过。",
    )
    dispatch.add_argument("--once", action="store_true", required=True, help="只派一次工")
    dispatch.add_argument("--root", default=".", help="仓库根（显式；测试用临时根）")
    dispatch.add_argument("--spec", default=None, help="派工规格路径（缺省 <root>/dispatch.json）")

    note = commands.add_parser(
        "note",
        help="worker 写 note / 督导轮询 inbox / 接手唤醒",
        description="note 只报告矛盾、歧义、风险与改进；affects_current 为真才唤醒。",
    )
    note_commands = note.add_subparsers(dest="note_command", required=True, parser_class=_Parser)
    post = note_commands.add_parser("post", help="原子发布一条 note")
    post.add_argument("--affects-current", action="store_true", dest="affects_current")
    post.add_argument("--kind", default="risk", help="contradiction/ambiguity/risk/improvement")
    post.add_argument("--text", default="worker note", help="note 正文")
    post.add_argument("--note-id", default=None, help="显式 note id（缺省按时间生成）")
    post.add_argument("--at", default=None, help="发布时间（UTC ISO-8601，缺省取当前时刻）")
    post.add_argument("--root", default=".")
    poll = note_commands.add_parser("poll", help="按 mtime/size 轮询 inbox 一次")
    poll.add_argument("--once", action="store_true", required=True)
    poll.add_argument("--json", action="store_true")
    poll.add_argument("--root", default=".")
    return parser


def _run_check(args: argparse.Namespace, model: Any) -> int:
    if args.dead_ends:
        issues = check_dead_ends(model=model)
        payload = _dead_ends_payload(issues)
        total = len(tuple(model.states()))
        success = f"flow check --dead-ends: {total} 个状态，0 死路"
    else:
        issues = check_ladder(model=model)
        payload = _ladder_payload(issues, model)
        success = (
            f"flow check --ladder: {len(tuple(model.tiers()))} 档、"
            f"{len(tuple(model.blocked_codes()))} 个 blocked 码、依赖门槛一致"
        )
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
        return 2 if issues else 0
    if issues:
        for issue in issues:
            print(f"{issue.code}: {issue.detail}", file=sys.stderr)
        print(f"flow: {len(issues)} 个问题", file=sys.stderr)
        return 2
    print(success)
    return 0


def dispatch(*, root: str = ".", spec_path: str | None = None) -> int:
    """``flow#dispatch``：跑一次派工并把一对事件写进 ``root`` 的账本。"""
    from . import dispatch as dispatch_module
    from . import ledger_core

    try:
        result = dispatch_module.once(root, spec_path=spec_path)
    except dispatch_module.DispatchError as exc:
        print(f"dispatch {exc.kind}: {exc.detail}", file=sys.stderr)
        return 2
    except ledger_core.LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"dispatch: {exc}", file=sys.stderr)
        return 2
    label = "recorded" if result.status == "recorded" else "duplicate(no-op)"
    tier = "-" if result.tier is None else str(result.tier)
    print(
        f"dispatch {result.dispatch_id}: {label} outcome={result.outcome} "
        f"tier={tier} duration={result.duration_s:.3f}s"
    )
    return result.exit_code


def note_post(*, root: str = ".", affects_current: bool = False, kind: str = "risk",
              text: str = "worker note", note_id: str | None = None,
              at: str | None = None) -> int:
    """``flow#note_post``：原子发布一条 note；``affects_current`` 决定是否唤醒。"""
    from . import ledger_store
    from . import note as note_module

    try:
        posted_at = at or ledger_store.utc_now_ms()
        note = note_module.Note(
            note_id=note_id or note_module.new_note_id(posted_at),
            at=posted_at, kind=kind,
            affects_current=bool(affects_current), text=text,
        )
        note_module.post(root, note)
        print(f"note {note.note_id}: posted at {posted_at} "
              f"affects_current={str(note.affects_current).lower()}")
        return 0
    except (note_module.NoteError, OSError, ValueError) as exc:
        print(f"note: {exc}", file=sys.stderr)
        return 2


def note_poll(*, root: str = ".", as_json: bool = False) -> int:
    """``flow#note_poll``：按 mtime/size 轮询一次 inbox。"""
    from . import note as note_module

    try:
        result = note_module.poll(root)
    except (note_module.NoteError, OSError, ValueError) as exc:
        print(f"note: {exc}", file=sys.stderr)
        return 2
    if as_json:
        payload = {
            "schema": NOTE_POLL_SCHEMA,
            "notes": [note.note_id for note in result.notes],
            "wake": [note.note_id for note in result.wake],
            "skipped": [
                {"name": item.name, "reason": item.reason, "detail": item.detail}
                for item in result.skipped
            ],
            "scanned": result.scanned,
        }
        print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    else:
        print(f"note poll: {len(result.notes)} 新条目，"
              f"{len(result.wake)} 条唤醒，跳过 {len(result.skipped)}")
    return 0


def _run_note(args: argparse.Namespace) -> int:
    if args.note_command == "post":
        return note_post(root=args.root, affects_current=args.affects_current,
                         kind=args.kind, text=args.text,
                         note_id=args.note_id, at=args.at)
    return note_poll(root=args.root, as_json=args.json)


def main(argv: Sequence[str] | None = None, *, model: Any = flow_model) -> int:
    """CLI 入口；返回进程退出码。"""
    try:
        args = _parser().parse_args(argv)
    except ValueError as exc:
        print(f"E_USAGE: {exc}", file=sys.stderr)
        return 2

    _reconfigure(sys.stdout)
    _reconfigure(sys.stderr)

    if args.command == "check":
        return _run_check(args, model)
    if args.command == "dispatch":
        return dispatch(root=args.root, spec_path=args.spec)
    return _run_note(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
