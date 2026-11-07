"""PRE-M6 可复跑证据：W1–W4 验收命令 + 12 条整轮门禁。

用法（仓库根）：``py -3 dispatch/PRE-M6/tools/run_evidence.py``

每组命令都记录**逐字命令、退出码与输出尾部**到 ``dispatch/PRE-M6/*.log``；
子进程统一用 UTF-8 解码，避免 Windows 控制台代码页把中文输出弄坏。
"""

from __future__ import annotations

import os
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DISPATCH = ROOT / "dispatch" / "PRE-M6"
PY = ["py", "-3"]

W1_W4 = [
    ("W1 unittest", ["-m", "unittest", "tests.test_milestones", "tests.test_arch_impact",
                     "tests.test_milestone_hold"]),
    ("W1 replay", ["dispatch/PRE-M6/tools/w1_replay.py"]),
    ("W1 milestones check", ["-m", "codist.milestones", "check"]),
    ("W1 impact check", ["-m", "codist.impact", "check"]),
    ("W2 unittest", ["-m", "unittest", "tests.test_portability",
                     "tests.test_drawing_codes_have_fix"]),
    ("W2 portability --all", ["-m", "codist.portability", "check", "--all"]),
    ("W3 unittest", ["-m", "unittest", "tests.test_capability_claim_binding",
                     "tests.test_plan_segments", "tests.test_contract_checklist"]),
    ("W3 trace unittest", ["-m", "unittest", "tests.test_code_capability_trace"]),
    ("W3 baseline query", ["dispatch/PRE-M6/tools/w3_query.py"]),
    ("W4 unittest", ["-m", "unittest", "tests.test_claims_init_reset_gate",
                     "tests.test_claims_init_merge"]),
]

GATES = [
    ("prd check", ["-m", "codist.prd", "check", "prd/PRD-0001.md"]),
    ("arch check", ["-m", "codist.arch", "check", "arch/ARCH-0001.md"]),
    ("milestones check", ["-m", "codist.milestones", "check"]),
    ("plan --check", ["-m", "codist.plan", "--check"]),
    ("sources check", ["-m", "codist.sources", "check", "--prd", "prd/PRD-0001.md"]),
    ("claims check", ["-m", "codist.claims", "check", "--prd", "prd/PRD-0001.md"]),
    ("prd_revision scan", ["-m", "codist.prd_revision", "scan"]),
    ("impact check", ["-m", "codist.impact", "check"]),
    ("portability check --all", ["-m", "codist.portability", "check", "--all"]),
    ("ledger verify --full", ["-m", "codist.ledger", "verify", "--full"]),
    ("review_debt check", ["-m", "codist.review_debt", "check"]),
    ("drawing check --stage list DRW-0015",
     ["-m", "codist.drawing", "check", "--stage", "list", "drawings/DRW-0015.md"]),
]


def _run(argv: list[str]) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.run(
        PY + argv, cwd=ROOT, env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=600, check=False,
    )


def _log(path: Path, title: str, rows: list[tuple[str, list[str]]]) -> int:
    failures = 0
    lines = [f"{title} @ {datetime.now().isoformat(timespec='seconds')}"]
    for label, argv in rows:
        done = _run(argv)
        command = "py -3 " + " ".join(argv)
        tail = (done.stdout + done.stderr).strip().splitlines()[-4:]
        lines.append("")
        lines.append(f"### {label}")
        lines.append(f"$ {command}")
        for item in tail:
            lines.append(f"    {item}")
        lines.append(f"    -> exit {done.returncode}")
        if done.returncode != 0:
            failures += 1
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{path.name}: {len(rows)} commands, {failures} non-zero")
    return failures


def main() -> int:
    failures = _log(DISPATCH / "receipts" / "commands.log",
                    "PRE-M6 W1-W4 acceptance", W1_W4)
    failures += _log(DISPATCH / "gates.log", "PRE-M6 12 round gates", GATES)
    return 0 if failures == 0 else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
