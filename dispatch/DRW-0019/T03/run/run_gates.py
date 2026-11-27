"""T03 的 15 条证据：逐条跑、落 ``run/NN-*.out``、把 out= + sha256 追加进 ``gates.log``。

用法（仓库根）::

    py dispatch/DRW-0019/T03/run/run_gates.py

只做三件事：跑图里写死的命令、按 ``exit``/首行码核对预期、追加证据行。
不写账本、不改产物；``gates.log`` 里除本脚本的 ``out=``/``sha256=`` 行外只有一行
``ANNOTATION``，且**不含精确时刻**（硬规矩 4）。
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
ANNOTATION = (
    "ANNOTATION DRW-0019/T03 全量证据由 run_gates.py 逐条追加；"
    "out= 与 sha256 对应当前 run/ 文件；ANNOTATION 不写精确时刻。"
)

#: (编号, 标签, 命令, 期望 exit, 期望首行前缀)
EVIDENCE: tuple[tuple[str, str, str, int, str], ...] = (
    ("01", "tests", "py -m unittest tests.test_rules_injection tests.test_skills_inventory "
                    "tests.test_plan_report -v", 0, ""),
    ("02", "red-rules", "py -m unittest tests.doctor.rules_check.Probe.test_c1_stale_version", 1, ""),
    ("03", "red-plan", "py -m unittest tests.plan.check.Probe.test_c1_byte_equal", 1, ""),
    ("04", "red-skills", "py -m unittest tests.doctor.skills_check.Probe.test_c1_skill_drift", 1, ""),
    ("05", "rules", "py -m codist.rules check", 0, ""),
    ("06", "rules-neg", "py -m codist.rules check --root tests/fixtures/rules/missing-version", 2,
     "E_FIELD_MISSING"),
    ("07", "plan", "py -m codist.plan --check", 0, ""),
    ("08", "plan-neg", "py -m codist.plan --check --root tests/fixtures/plan/bom", 2, "E_DOC_BOM"),
    ("09", "skills", "py -m codist.doctor --skills", 0, ""),
    ("10", "skills-neg", "py -m codist.doctor --skills --root tests/fixtures/skills/over-limit", 2,
     "E_FIELD_OUT_OF_RANGE"),
    ("11", "drawing19", "py -m codist.drawing check drawings/DRW-0019.md --stage list", 0, ""),
    ("12", "prd", "py -m codist.prd check prd/PRD-0001.md", 0, ""),
    ("13", "claims", "py -m codist.claims check", 0, ""),
    ("14", "registry", "py -m codist.drawing registry rebuild --check", 0, ""),
    ("15", "unittest-all", "py -m unittest discover -s tests -t .", 0, ""),
)


def _environment() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    return env


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _append_gate(line: str) -> None:
    with GATES.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")


def main() -> int:
    RUN.mkdir(parents=True, exist_ok=True)
    if not GATES.exists():
        _append_gate(ANNOTATION)
    failures: list[str] = []
    rows: list[str] = []
    for number, label, command, expected, first in EVIDENCE:
        target = RUN / f"{number}-{label}.out"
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
        combined = done.stdout
        if done.stderr:
            combined = combined + done.stderr
        target.write_text(combined, encoding="utf-8", newline="\n")
        digest = _digest(target)
        _append_gate(
            f"{number} {label} exit={done.returncode} out=run/{target.name} "
            f"sha256={digest} cmd={command}"
        )
        first_line = combined.splitlines()[0] if combined.splitlines() else ""
        problems = []
        if done.returncode != expected:
            problems.append(f"exit={done.returncode} 期望 {expected}")
        if first and not first_line.startswith(first):
            problems.append(f"首行={first_line!r} 期望以 {first} 开头")
        state = "ok" if not problems else "; ".join(problems)
        if problems:
            failures.append(f"{number} {label}: {state}")
        rows.append(f"{number} {label:12} exit={done.returncode:<2} {state}")

    for row in rows:
        print(row)
    if failures:
        print("\n未达预期：", file=sys.stderr)
        for item in failures:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print(f"\n15 条证据全部符合预期；gates.log 已追加 15 行。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
