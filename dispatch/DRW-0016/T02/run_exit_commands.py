"""T02 的四条退出命令 runner：跑真实子进程并把 stdout/stderr/退出码写成 UTF-8 收据。

    py -3 dispatch/DRW-0016/T02/run_exit_commands.py

它不改仓库：只把结果写到同目录的 ``exit_commands.txt``。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / "exit_commands.txt"

COMMANDS = (
    ("CMD1", ["-m", "unittest", "tests.test_audit_fixes.ReviewRecord",
              "tests.test_audit_fixes.SignIdentity", "-v"]),
    ("CMD2", ["-m", "unittest", "tests.test_prd_checks", "tests.test_prd_consistency",
              "tests.test_prd_cases_contract"]),
    ("CMD3", ["-m", "codist.prd", "check", "prd/PRD-0001.md"]),
    ("CMD4", ["-m", "codist.drawing", "check", "drawings/DRW-0016.md", "--stage", "list"]),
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
            timeout=600, check=False,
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
