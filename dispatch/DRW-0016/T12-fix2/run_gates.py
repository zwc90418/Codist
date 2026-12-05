"""DRW-0016/T12-fix2 证据运行器：只追加 ``run/gates.log``（``out=`` + sha256）。

用法（在仓库根）::

    py dispatch/DRW-0016/T12-fix2/run_gates.py

全部命令都在**真实仓库根**跑，但都是任务书允许的只读形态；写账本/写工作树的
``closure check`` 端到端只在 ``tests/test_t12fix2_write_isolation.py`` 里对
``%TEMP%`` 整仓副本执行，本脚本**不**对真实根跑收口。

``gates.log`` 只记 ``cmd / exit / expect / out / sha256``，不写精确时刻。
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUN = Path(__file__).resolve().parent / "run"

#: (编号, 文件名, argv, 期望退出码)
COMMANDS: list[tuple[str, str, list[str], int]] = [
    ("01", "review-closure",
     ["-m", "unittest", "tests.test_review_closure", "-v"], 0),
    ("02", "resign-gate",
     ["-m", "unittest", "tests.test_t12fix_resign_gate", "-v"], 0),
    ("90", "unittest-all",
     ["-m", "unittest", "discover", "-s", "tests", "-t", "."], 0),
    ("91", "plan", ["-m", "codist.plan", "--check"], 0),
    ("92", "claims", ["-m", "codist.claims", "check"], 0),
    ("93", "registry",
     ["-m", "codist.drawing", "registry", "rebuild", "--check"], 0),
    ("94", "prd", ["-m", "codist.prd", "check", "prd/PRD-0001.md"], 0),
    ("95", "review-debt", ["-m", "codist.review_debt", "check"], 0),
    ("96", "doctor", ["-m", "codist.doctor", "--skills"], 0),
]


def _environment() -> dict[str, str]:
    return dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8",
                PYTHONUTF8="1")


def _run(argv: list[str]) -> tuple[int, bytes]:
    completed = subprocess.run(
        [sys.executable, *argv], cwd=ROOT, env=_environment(),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=2400, check=False,
    )
    return completed.returncode, completed.stdout


def _record(display: str, code: int, expected: int, output: Path,
            payload: bytes) -> bool:
    output.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    line = (
        f"cmd: {display}\texit={code}\texpect={expected}\t"
        f"out=run/{output.name}\tsha256={digest}"
    )
    print(line)
    with (RUN / "gates.log").open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
    return code == expected


def main() -> int:
    RUN.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    for number, name, argv, expected in COMMANDS:
        code, payload = _run(argv)
        if not _record(f"py {' '.join(argv)}", code, expected,
                       RUN / f"{number}-{name}.out", payload):
            failures.append(f"{number}-{name}: exit {code} != {expected}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
