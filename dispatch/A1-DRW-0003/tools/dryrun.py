"""DRW-0003 rev17 干跑：逐任务逐步骤跑 run.cmd，落 run/dryrun/*.out 与 summary.json。

C-06/C-07 是 M1 收口时的历史命令（不在 done_when.evidence 里）：C-07 会写事件，
C-06 会复跑 M1 的 186 条证据；两者都不在真仓跑，留给 %TEMP% 副本。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "dispatch" / "A1-DRW-0003" / "run" / "dryrun"

STEPS = [
    ("T01", "C-01", "{python} -m unittest tests.test_ledger_core_closure"),
    ("T01", "C-02", "{python} -m unittest tests.test_capability_table tests.test_ledger_schema"),
    ("T01", "C-03", "{python} -m unittest tests.test_milestone_close"),
    ("T02", "C-01", "{python} -m unittest tests.test_milestone_close"),
    ("T02", "C-02", "{python} -m unittest tests.test_closure_idempotent"),
    ("T02", "C-03", "{python} -m unittest tests.test_contract_closure_e2e"),
    ("T02", "C-04", "{python} -m unittest tests.test_closure_idempotent"),
    ("T02", "C-05", "{python} -m unittest tests.test_milestone_close"),
    ("T03", "C-01", "{python} -m unittest discover -s dispatch/A1-DRW-0003/tools -t dispatch/A1-DRW-0003/tools -p test_closure_reject.py"),
    ("T03", "C-02", "{python} -m unittest tests.test_milestone_close"),
    ("T04", "C-01", "{python} -m unittest tests.test_milestone_frozen"),
    ("T04", "C-02", "{python} -m unittest tests.test_milestone_close"),
    ("T05", "C-01", "{python} -m unittest tests.test_manual_milestone tests.test_contract_checklist"),
    ("T05", "C-02", "{python} -m unittest tests.test_milestone_close"),
    ("T06", "C-01", "{python} -m unittest tests.test_closed_milestones"),
    ("T06", "C-02", "{python} -m unittest tests.test_declaration_model tests.test_ledger_schema"),
    ("T06", "C-03", "{python} -m unittest tests.test_milestone_close"),
    ("T07", "C-01", "{python} -m unittest tests.test_closure_idempotent"),
    ("T07", "C-02", "{python} -m unittest tests.test_contract_closure_e2e"),
    ("T07", "C-03", "{python} -m codist.ledger verify --full"),
    ("T07", "C-04", "{python} -m unittest discover -s tests -t ."),
    ("T07", "C-05", "{python} -m unittest discover -s dispatch/A1-DRW-0003/tools -t dispatch/A1-DRW-0003/tools -p test_ledger_unchanged.py"),
    ("T07", "C-06", "{python} -m codist.closure check --milestone M1"),
    ("T07", "C-07", "{python} -m codist.closure confirm --milestone M1"),
]
SKIP_REAL = {"C-06", "C-07"}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    summary = []
    failures = 0
    for task, run_id, template in STEPS:
        if run_id in SKIP_REAL:
            summary.append(
                {
                    "task": task,
                    "run": run_id,
                    "cmd": template,
                    "exit": None,
                    "status": "deferred-to-temp-copy",
                    "seconds": 0,
                }
            )
            continue
        cmd = template.replace("{python}", sys.executable)
        started = time.time()
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=900,
            check=False,
        )
        elapsed = round(time.time() - started, 1)
        output = (
            f"$ {template}\n"
            f"exit={result.returncode}  seconds={elapsed}\n"
            f"--- stdout ---\n{result.stdout}\n"
            f"--- stderr ---\n{result.stderr}\n"
        )
        (OUT / f"{task}-{run_id}.out").write_text(output, encoding="utf-8")
        lines = [line for line in (result.stdout + "\n" + result.stderr).splitlines() if line.strip()]
        summary.append(
            {
                "task": task,
                "run": run_id,
                "cmd": template,
                "exit": result.returncode,
                "status": "pass" if result.returncode == 0 else "fail",
                "seconds": elapsed,
                "tail": lines[-1][:160] if lines else "",
            }
        )
        if result.returncode != 0:
            failures += 1
        print(f"{task}/{run_id} exit={result.returncode} {elapsed}s")
    (OUT / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
