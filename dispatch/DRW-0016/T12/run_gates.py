"""DRW-0016/T12 证据运行器：只追加 ``run/gates.log``（``out=`` + sha256）。

用法（在仓库根）::

    py dispatch/DRW-0016/T12/run_gates.py

每条命令的 stdout+stderr 落 ``run/<编号>-<名>.out``；``gates.log`` 只记
``cmd / exit / expect / out / sha256``，不写精确时刻（可复跑、可对账）。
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
    ("01", "gates-probe", ["-m", "unittest", "tests.review.gates.probe"], 1),
    ("02", "review-gates", ["-m", "unittest", "tests.test_m6_review.ReviewGates", "-v"], 0),
    ("03", "review-argue", ["-m", "unittest", "tests.test_m6_review.ReviewArgue", "-v"], 0),
    ("04", "review-history", ["-m", "unittest", "tests.test_m6_review.ReviewHistory", "-v"], 0),
    ("05", "dispute", ["-m", "unittest", "tests.test_dispute_contract.Dispute", "-v"], 0),
    ("06", "consumers", ["-m", "unittest", "tests.test_m6_review.ReviewGatesConsumers", "-v"], 0),
    ("07", "dispute-filter", ["-m", "unittest", "tests.test_dispute_contract.DisputeFilter", "-v"], 0),
    ("08", "review-closure-regress", ["-m", "unittest", "tests.test_review_closure", "-v"], 0),
    ("90", "unittest-all", ["-m", "unittest", "discover", "-s", "tests", "-t", "."], 0),
    ("91", "plan", ["-m", "codist.plan", "--check"], 0),
    ("92", "claims", ["-m", "codist.claims", "check"], 0),
    ("93", "registry", ["-m", "codist.drawing", "registry", "rebuild", "--check"], 0),
    ("94", "drawing16", ["-m", "codist.drawing", "check", "drawings/DRW-0016.md"], 0),
    ("95", "prd", ["-m", "codist.prd", "check", "prd/PRD-0001.md"], 0),
    ("96", "review-debt", ["-m", "codist.review_debt", "check"], 0),
    ("97", "doctor", ["-m", "codist.doctor", "--skills"], 0),
]


def main() -> int:
    RUN.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8")
    failures: list[str] = []
    for number, name, argv, expected in COMMANDS:
        output = RUN / f"{number}-{name}.out"
        completed = subprocess.run(
            [sys.executable, *argv], cwd=ROOT, env=environment,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=2400,
            check=False,
        )
        output.write_bytes(completed.stdout)
        digest = hashlib.sha256(completed.stdout).hexdigest()
        line = (
            f"cmd: py {' '.join(argv)}\texit={completed.returncode}\t"
            f"expect={expected}\tout=run/{output.name}\tsha256={digest}"
        )
        print(line)
        with (RUN / "gates.log").open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
        if completed.returncode != expected:
            failures.append(f"{number}-{name}: exit {completed.returncode} != {expected}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
