"""DRW-0016/T07 证据工具：跑一条命令、落 .out、把 exit 与 sha256 追加进 gates.log。

只允许本工具（或直接命令）追加 ``gates.log``；行格式与既有的 T01/T02 收据一致：

    NN label exit=N out=run/NN-*.out sha256=<64hex> cmd=<原命令>

``ANNOTATION`` 行只写相对路径与口径，不写精确时刻。SHA-256 永远按落盘文件字节重算，
不从命令输出里抄。命令在 ``F:\\codist`` 下执行，``PYTHONPATH=src``、``PYTHONIOENCODING=utf-8``。
"""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent  # dispatch/DRW-0016/T07/run
TASK = BASE.parent
REPO = TASK.parents[2]
GATES = BASE / "gates.log"


def _run(args: argparse.Namespace) -> int:
    output = BASE / args.out
    output.parent.mkdir(parents=True, exist_ok=True)
    environment = dict(
        os.environ,
        PYTHONPATH=str(REPO / "src"),
        PYTHONIOENCODING="utf-8",
    )
    command = [sys.executable, "-m", *args.argv] if args.module else list(args.argv)
    if args.shell:
        completed = subprocess.run(
            args.shell, cwd=REPO, env=environment, capture_output=True,
            text=True, encoding="utf-8", errors="replace", shell=True, check=False,
        )
        shown = args.shell
    else:
        completed = subprocess.run(
            command, cwd=REPO, env=environment, capture_output=True,
            text=True, encoding="utf-8", errors="replace", check=False,
        )
        shown = ("py -m " if args.module else "py ") + " ".join(args.argv)
    body = (completed.stdout or "") + (completed.stderr or "")
    output.write_text(body, encoding="utf-8", newline="\n")
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    label = f"{args.index} {args.label} exit={completed.returncode} " \
            f"out=run/{args.out} sha256={digest} cmd={shown}"
    with GATES.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(label + "\n")
    print(label)
    if args.expect is not None and completed.returncode != args.expect:
        print(
            f"E_EXPECT: 期望 exit={args.expect}，实际 {completed.returncode}",
            file=sys.stderr,
        )
        return 3
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="run-gate")
    parser.add_argument("--index", required=True)
    parser.add_argument("--label", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--expect", type=int)
    parser.add_argument("--module", action="store_true",
                        help="argv 按 `py -m ...` 解释")
    parser.add_argument("--shell", default="", help="替代 argv 的整条命令（仅需要管道时）")
    parser.add_argument("argv", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    args.argv = [item for item in args.argv if item != "--"]
    if not args.shell and not args.argv:
        parser.error("缺命令")
    return _run(args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
