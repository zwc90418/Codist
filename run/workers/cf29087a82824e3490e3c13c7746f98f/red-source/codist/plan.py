"""施工进度：把 PRD、图纸与账本派生成 ``docs/PROGRESS.md``。

只读派生，不写账本、不改 PRD 或图纸。``--check`` 用于在 CI 或提交前发现
生成物过期（REQ-33 / AC-42 / AC-43）：

- 生成物必须是**纯 markdown 表格**：``--check`` 见到代码围栏就拒，不把它当“未过期”；
- 编码族拒绝走 ``E_DOC_BOM``（它的 fix 就是“以 UTF-8 无 BOM 重新保存文件”）：
  UTF-8 BOM 与非法 UTF-8 都不可判定；
- 复算按**字节**比对，不按文本比对：换行/尾随空白的差异同样算过期；
- 生成器不取墙钟，同一输入两次生成逐字节相同。
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from .ledger_core import LedgerBusy, LedgerError
from .ledger_store import Ledger
from .plan_inputs import derive, load_events
from .plan_render import render

TARGET = Path("docs") / "PROGRESS.md"
PROGRESS_STALE_CODE = "E_PROGRESS_STALE"
BOM = b"\xef\xbb\xbf"
FENCE = "```"
#: 报告的状态（``--check`` 的判定面）；``code`` 非空即拒绝。
PROGRESS_STATES = ("OK", "MISSING", "BOM", "FENCE", "STALE")


@dataclass(frozen=True, slots=True)
class ProgressStatus:
    """一次 ``plan --check`` 判定的结果；``code`` 非空即退出 2。"""

    state: str
    code: str = ""
    detail: str = ""


def _encoding_status(target: Path) -> ProgressStatus | None:
    """编码与形状的**前置**拒绝：不需要派生结果就能判。

    放在输入校验之前是有意的：BOM / 代码围栏是文件自身的事实，缺 PRD 或账本
    不该掩盖它。文件不存在返回 ``None``，交给后面的输入校验与 MISSING 分支。
    """
    if not target.is_file():
        return None
    try:
        raw = target.read_bytes()
    except OSError:
        return None
    if raw.startswith(BOM):
        return ProgressStatus(
            "BOM", "E_DOC_BOM", f"{TARGET} 以 UTF-8 BOM 开头；坏编码不能当成“未过期”放行"
        )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return ProgressStatus(
            "BOM", "E_DOC_BOM", f"{TARGET} 不是合法 UTF-8；以 UTF-8 无 BOM 重新保存"
        )
    if FENCE in text:
        return ProgressStatus(
            "FENCE",
            PROGRESS_STALE_CODE,
            f"{TARGET} 里出现了代码围栏；进度报告必须是纯 markdown 表格（不含代码块）",
        )
    return None


def check_progress(root: str | Path = ".", expected: str | None = None) -> ProgressStatus:
    """复算并逐字节比对 ``docs/PROGRESS.md``；``expected`` 省略时现场派生。"""
    base = Path(root)
    target = base / TARGET
    pre = _encoding_status(target)
    if pre is not None:
        return pre
    if not target.is_file():
        return ProgressStatus("MISSING", "E_PROGRESS_MISSING", f"{TARGET} 不存在；先跑 --write")
    if expected is None:
        expected = render(derive(base))
    if target.read_bytes() != expected.encode("utf-8"):
        return ProgressStatus(
            "STALE",
            "E_PROGRESS_STALE",
            f"{TARGET} 与派生结果不一致（逐字节比对）；跑 --write 重新生成",
        )
    return ProgressStatus("OK", "", f"{TARGET} 与派生结果逐字节一致")


def _parser():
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
    target = root / TARGET
    if args.check:
        # 编码 / 围栏先判：它们是文件自身的事实，不能因为输入缺失就被掩盖。
        pre = _encoding_status(target)
        if pre is not None:
            print(f"{pre.code}: {pre.detail}", file=sys.stderr)
            return 2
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

    if args.stdout:
        # 逐字节预览：写原始 UTF-8 字节，避免 Windows 文本模式的换行翻译
        # 让 stdout 与 --write 的产物不一致（AC-42 的“同一输入逐字节相同”）。
        data = text.encode("utf-8")
        buffer = getattr(sys.stdout, "buffer", None)
        if buffer is not None:
            sys.stdout.flush()
            buffer.write(data)
            buffer.flush()
        else:  # pragma: no cover - 测试里 redirect_stdout 到 StringIO
            sys.stdout.write(text)
        return 0
    if args.check:
        status = check_progress(root, text)
        if status.code:
            print(f"{status.code}: {status.detail}", file=sys.stderr)
            return 2
        print(f"{TARGET} 与派生结果一致")
        return 0

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"已写入 {TARGET}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
