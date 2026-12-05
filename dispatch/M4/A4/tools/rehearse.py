"""A4 副本演练：把候选复制成 `drawings/DRW-0014.md`，在 %TEMP% 副本里跑注册前校验。

真实仓库不动：所有写操作只发生在临时副本；结束时打印副本账本行数与真实账本行数，
以及 12 张存量图的 `--stage list` 结果。退出码只反映“演练脚本本身是否跑完”，
各命令的退出码逐条打印在输出里。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(".").resolve()
CANDIDATE = ROOT / "dispatch" / "M4" / "A4" / "DRW-0014.candidate.md"
PLACEHOLDER = ROOT / "dispatch" / "M4" / "A4" / "registration" / "reviews" / "DRW-0014.rev1.placeholder.json"
IGNORE = shutil.ignore_patterns(".git", "__pycache__", "*.lock")


def run(args: list[str], cwd: Path) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(cwd / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    completed = subprocess.run(
        args, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
    )
    return completed.returncode, completed.stdout


def ledger_lines(root: Path) -> int:
    path = root / "ledger" / "current.jsonl"
    if not path.exists():
        return 0
    with path.open("rb") as handle:
        return sum(1 for _ in handle)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if not CANDIDATE.exists():
        print(f"候选不存在：{CANDIDATE}", file=sys.stderr)
        return 3
    tmp = Path(tempfile.mkdtemp(prefix="m4a4-"))
    try:
        for item in ROOT.iterdir():
            if item.name in {".git", "__pycache__"} or item.name.endswith(".lock"):
                continue
            target = tmp / item.name
            if item.is_dir():
                shutil.copytree(item, target, ignore=IGNORE)
            else:
                shutil.copy2(item, target)
        drawings = tmp / "drawings"
        (drawings / "DRW-0014.md").write_bytes(CANDIDATE.read_bytes())
        reviews = tmp / "reviews"
        reviews.mkdir(exist_ok=True)
        (reviews / PLACEHOLDER.name).write_bytes(PLACEHOLDER.read_bytes())

        print(f"# tmp={tmp}")
        print(f"# real ledger lines={ledger_lines(ROOT)}")
        print(f"# tmp ledger lines before={ledger_lines(tmp)}")

        for stage in ("list", "full"):
            code, output = run(
                [sys.executable, "-m", "codist.drawing", "check", "--stage", stage,
                 "drawings/DRW-0014.md"],
                tmp,
            )
            print(f"\n[cmd] py -m codist.drawing check --stage {stage} drawings/DRW-0014.md")
            print(f"[exit] {code}")
            print(output.rstrip())
        print(f"\n# tmp ledger lines after={ledger_lines(tmp)}")

        old = sorted(p.name for p in (tmp / "drawings").glob("DRW-*.md")
                     if p.name != "DRW-0014.md")
        print(f"\n# 存量图 {len(old)} 张 --stage list：")
        for name in old:
            code, output = run(
                [sys.executable, "-m", "codist.drawing", "check", "--stage", "list",
                 f"drawings/{name}"],
                tmp,
            )
            first = output.strip().splitlines()[0] if output.strip() else ""
            print(f"[{name}] exit={code} {first[:120]}")
        print(f"# real ledger lines after={ledger_lines(ROOT)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
