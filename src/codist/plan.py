"""施工进度：把 PRD、图纸与账本派生成 ``docs/PROGRESS.md``。

只读派生，不写账本、不改 PRD 或图纸。``--check`` 用于在 CI 或提交前发现
生成物过期。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ledger_core import LedgerBusy, LedgerError
from .ledger_store import Ledger
from .plan_model import derive, load_events
from .plan_render import render

TARGET = Path("docs") / "PROGRESS.md"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="codist.plan", description="生成施工进度表")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="写入 docs/PROGRESS.md")
    group.add_argument("--check", action="store_true", help="校验生成物是否过期")
    group.add_argument("--stdout", action="store_true", help="打印到标准输出")
    parser.add_argument("--root", default=".", help="仓库根目录")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    root = Path(args.root)
    missing = [
        str(path)
        for path in (root / "docs" / "plan.milestones.json",)
        if not path.exists()
    ]
    if not any((root / "prd").glob("*.md")):
        missing.insert(0, "prd/*.md（含 codist-prd 机器块）")
    if missing:
        print("E_INPUT: 生成进度所需的输入还没就位：", file=sys.stderr)
        for item in missing:
            print(f"  - {item}", file=sys.stderr)
        print("里程碑划分由 codist.milestones 生成；PRD 由 codist.prd register 注册。", file=sys.stderr)
        return 3
    try:
        # plan 是同一读取面的第二个读者：和写者共用一把锁，避免读到写到一半的段。
        # 账本目录整个不存在时不能拿锁（锁会尝试初始化账本），按"输入没就位"处理。
        if not (root / "ledger").is_dir():
            print("E_LEDGER_EMPTY: 生成进度所需的输入还没就位：账本没有事件", file=sys.stderr)
            return 3
        with Ledger(root).locked():
            if not load_events(root):
                print("E_LEDGER_EMPTY: 生成进度所需的输入还没就位：账本没有事件", file=sys.stderr)
                return 3
            text = render(derive(root))
    except LedgerBusy as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 4
    except LedgerError as exc:
        print(f"{exc.code}: {exc.detail}", file=sys.stderr)
        return 2
    target = root / TARGET

    if args.stdout:
        sys.stdout.write(text)
        return 0
    if args.check:
        if not target.exists():
            print(f"E_PROGRESS_MISSING: {TARGET} 不存在；先跑 --write", file=sys.stderr)
            return 2
        if target.read_text(encoding="utf-8") != text:
            print(f"E_PROGRESS_STALE: {TARGET} 与派生结果不一致；跑 --write 重新生成", file=sys.stderr)
            return 2
        print(f"{TARGET} 与派生结果一致")
        return 0

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"已写入 {TARGET}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
