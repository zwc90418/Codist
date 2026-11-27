"""T03 的 12 条步骤证据：逐字跑图纸里写死的命令，落 ``run/C-NN.out`` 并追加 gates.log。

用法（仓库根）::

    py dispatch/DRW-0019/T03/run/run_steps.py

命令与期望退出码逐字取自 ``drawings/DRW-0019.md`` rev4 的 T03 ``steps``，**不许改**。
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUN = ROOT / "dispatch" / "DRW-0019" / "T03" / "run"
GATES = RUN / "gates.log"

#: (步骤号, 期望 exit, 命令)
STEPS: tuple[tuple[str, int, str], ...] = (
    ("C-01", 1, "py -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version"),
    ("C-02", 0, "py -m unittest tests.test_rules_injection.RuleCheck"),
    ("C-03", 0, "py -m codist.rules check"),
    ("C-04", 0, "py -m unittest tests.test_rules_injection.RuleBlock"),
    ("C-05", 1, "py -m unittest tests.plan.check.Probe.test_c1_byte_equal"),
    ("C-06", 0, "py -m unittest tests.test_plan_report.ProgressReport"),
    ("C-07", 0, "py -m codist.plan --check"),
    ("C-08", 0, "py -m unittest tests.test_plan_report.StaleReport"),
    ("C-09", 0, "py -m unittest tests.test_plan_report.ReportShape"),
    ("C-10", 1, "py -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift"),
    ("C-11", 0, "py -m unittest tests.test_skills_inventory"),
    ("C-12", 0, "py -m codist.doctor --skills"),
)


def _environment() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def main() -> int:
    RUN.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    for name, expected, command in STEPS:
        target = RUN / f"{name}.out"
        done = subprocess.run(
            command,
            cwd=ROOT,
            env=_environment(),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=1800,
            check=False,
        )
        combined = done.stdout + done.stderr
        target.write_text(combined, encoding="utf-8", newline="\n")
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        with GATES.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(
                f"{name} exit={done.returncode} out=run/{target.name} "
                f"sha256={digest} cmd={command}\n"
            )
        state = "ok" if done.returncode == expected else f"期望 {expected}"
        print(f"{name} exit={done.returncode:<2} {state}")
        if done.returncode != expected:
            failures.append(f"{name}: exit={done.returncode} 期望 {expected}")
    if failures:
        print("\n未达预期：", file=sys.stderr)
        for item in failures:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print("\n12 条步骤证据全部符合图里的期望。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
