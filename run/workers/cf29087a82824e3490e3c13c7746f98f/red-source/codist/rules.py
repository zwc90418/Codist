"""``codist.rules``：规则块的四态查询命令面（REQ-29 / AC-41 / AC-46）。

判定与注入的唯一权威在 :mod:`codist.doctor` 的 ``doctor#rules_check``；本模块只做参数
与退出码，不复制任何判定逻辑：

    python -m codist.rules check [--root .]

四态：``OK`` / ``STALE`` / ``DRIFT`` / ``MISSING``。

- ``OK``：版本与 digest 都和工具当前值一致 → 退出 0；
- ``MISSING``：文件里没有规则块（未注入）→ 退出 0，只报告；注入与“未确认阻塞开工”
  由 ``doctor --rules``（``BLOCK_CONFIRM_REQUIRED``）判，不在查询命令里冒充；
- ``STALE``：版本或 digest 与工具不一致 → 退出 2，绝不静默使用；
- ``DRIFT``：块形状坏（缺 version / digest、标记不成对、重复块）→ 退出 2，
  首行给已登记的窄码（``E_FIELD_MISSING`` / ``E_BLOCK_MISSING`` /
  ``E_BLOCK_DUPLICATE`` / ``E_TYPE_MISMATCH`` / ``E_FIELD_OUT_OF_RANGE``）。

``E_RULE_STALE`` 不在 ``KNOWN_REJECT_CODES`` 里（图纸 §7），所以 STALE 用状态词而不是
新造码；本条与 ``SKILL_DRIFT`` 的码表缺口由图纸的 ``propose(repair)`` 承接。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from . import doctor


class _Parser(argparse.ArgumentParser):
    """用法错误一律退出 3（与各模块入口一致），不抛 traceback。"""

    def error(self, message: str) -> None:
        raise ValueError("invalid or missing command arguments")


def _parser() -> argparse.ArgumentParser:
    parser = _Parser(
        prog="{python} -m codist.rules",
        description="规则块四态查询：读实际在用的规则文件，报版本与 digest 是否过期",
    )
    sub = parser.add_subparsers(dest="command")
    check = sub.add_parser("check", help="读规则块并输出版本 / digest 四态")
    check.add_argument("--root", default=".", help="项目根目录")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
    except ValueError:
        print("E_USAGE: invalid arguments（用法：check [--root .]）", file=sys.stderr)
        return 3
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if args.command is None:
        print("E_USAGE: 缺子命令；用法：codist.rules check [--root .]", file=sys.stderr)
        return 3

    status = doctor.check_rules(Path(args.root))
    if status.code:
        suffix = f"（{status.file}）" if status.file else ""
        print(f"{status.code}: {status.message}{suffix}", file=sys.stderr)
        return 2
    if status.state in ("STALE", "DRIFT"):
        # STALE / DRIFT-without-code 没有已登记码（图 §7）：用状态词阻塞，不新造 E_ 码。
        print(f"{status.state}: {status.message}（{status.file}）", file=sys.stderr)
        return 2

    print(f"规则块状态: {status.state}")
    print(f"规则文件: {status.file or '（判断不了，需要问人）'}")
    if status.state == "OK":
        print(f"版本: {status.version}（工具 {doctor.RULES_VERSION}）")
        print(f"digest: {status.digest}（工具 {doctor.rules_digest()}）")
        print(f"说明: {status.message}")
        return 0
    print(f"说明: {status.message}")
    print(
        "提示: 规则块还没注入；开工前必须写进实际在用的规则文件并请项目方确认"
        "（BLOCK_CONFIRM_REQUIRED）。"
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
