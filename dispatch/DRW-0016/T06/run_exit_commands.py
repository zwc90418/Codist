"""T06 的退出命令 runner：跑真实子进程，把 stdout/stderr/退出码写成 UTF-8 收据。

    py -3 dispatch/DRW-0016/T06/run_exit_commands.py

只写同目录的 ``exit_commands.txt``，不改仓库任何产物。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "exit_commands.txt"

COMMANDS = (
    ("CMD1", ["-m", "unittest", "discover", "-s", "tests",
              "-p", "test_arch_impact*.py", "-t", "."]),
    ("CMD2", ["-m", "unittest", "discover", "-s", "tests",
              "-p", "test_milestone*.py", "-t", "."]),
    ("CMD3", ["-m", "unittest", "discover", "-s", "tests",
              "-p", "test_impact*.py", "-t", "."]),
    ("CMD4", ["-m", "codist.impact", "check", "--root", ".",
              "--now", "2026-11-08T21:00:00+08:00"]),
    ("CMD5", ["-m", "codist.milestones", "check", "--root", "."]),
    # 通道④ 的两条正反例（图纸 W-15 e2e 的同一条；本任务新建的是后一个文件）。
    ("CMD6", ["-m", "unittest", "tests.test_audit_impact_channel",
              "tests.test_audit_impact_grant_gate"]),
)


def main() -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    chunks: list[str] = []
    codes: dict[str, int] = {}
    for name, argv in COMMANDS:
        result = subprocess.run(
            [sys.executable, *argv], cwd=str(ROOT), env=env,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=900, check=False,
        )
        codes[name] = result.returncode
        chunks.append(f"=== {name} ===\n$ py -3 {' '.join(argv)}\n"
                      f"{result.stdout}{result.stderr}{name}_EXIT={result.returncode}\n")
    OUT.write_text("\n".join(chunks), encoding="utf-8", newline="\n")
    print(f"written {OUT.relative_to(ROOT).as_posix()}")
    for name, code in codes.items():
        print(f"{name}_EXIT={code}")
    return 0 if all(code == 0 for code in codes.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
