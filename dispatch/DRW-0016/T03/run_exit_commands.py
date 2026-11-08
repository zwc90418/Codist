"""跑 T03 的四条退出命令并把原始输出落进 ``exit_commands.txt``（可重跑）。

用法（仓库根）：``py -3 dispatch/DRW-0016/T03/run_exit_commands.py``
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = HERE / "exit_commands.txt"

COMMANDS = [
    ("CMD1", ["-m", "unittest", "tests.test_audit_fixes.WaiverGrant",
              "tests.test_audit_fixes.Resign", "-v"]),
    ("CMD2", ["-m", "unittest", "tests.test_ledger_core", "tests.test_prd_revision",
              "tests.test_prd_consistency"]),
    ("CMD3", ["-m", "codist.ledger", "verify", "--full"]),
    ("CMD4", ["-m", "codist.prd", "check", "prd/PRD-0001.md"]),
]


def _env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str((ROOT / "src").resolve())
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def main() -> int:
    chunks: list[str] = [
        "# DRW-0016 / T03 四条退出命令的原始输出（run_exit_commands.py 生成）",
        "",
        f"python: {sys.version.split()[0]}  ({Path(sys.executable).name})",
        f"root: {ROOT}",
        "",
    ]
    failed = 0
    for name, argv in COMMANDS:
        result = subprocess.run(
            [sys.executable, *argv], cwd=str(ROOT), env=_env(),
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=900, check=False,
        )
        chunks += [
            f"## {name}: py -3 {' '.join(argv)}",
            f"EXIT={result.returncode}",
            "--- stdout ---",
            result.stdout.rstrip("\n"),
            "--- stderr ---",
            result.stderr.rstrip("\n"),
            "",
        ]
        if result.returncode != 0:
            failed += 1
        print(f"{name}_EXIT={result.returncode}")
    chunks.append(f"# 汇总：{len(COMMANDS) - failed}/{len(COMMANDS)} 条退 0")
    OUT.write_text("\n".join(chunks) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
