"""Run the 12 gates (design §终验) plus the full suite; write a compact log.

Usage: py -X utf8 dispatch/M9/gates.py [--milestone M8C]
"""

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PY = sys.executable
MILESTONE = "M8"
if "--milestone" in sys.argv:
    MILESTONE = sys.argv[sys.argv.index("--milestone") + 1]
SKIP_SUITE = "--no-suite" in sys.argv

GATES = [
    ("01-full-suite", ["-m", "unittest", "discover", "-s", "tests", "-t", "."]),
    ("02-prd", ["-m", "codist.prd", "check", "prd/PRD-0001.md"]),
    ("03-sources", ["-m", "codist.sources", "check", "--prd", "prd/PRD-0001.md"]),
    ("04-claims", ["-m", "codist.claims", "check", "--prd", "prd/PRD-0001.md", "--strict"]),
    ("05-arch", ["-m", "codist.arch", "check", "arch/ARCH-0001.md"]),
    ("06-milestones", ["-m", "codist.milestones", "check"]),
    ("07-impact", ["-m", "codist.impact", "check"]),
    ("07b-impact-cone", ["-m", "codist.impact_cone", "check"]),
    ("08-doctor", ["-m", "codist.doctor"]),
    ("09-closure", ["-m", "codist.closure", "check", "--milestone", MILESTONE]),
    ("10-plan", ["-m", "codist.plan", "--check"]),
    ("11-portability", ["-m", "codist.portability", "check", "--all"]),
    ("11b-ledger", ["-m", "codist.ledger", "verify", "--full"]),
    ("12-review-debt", ["-m", "codist.review_debt", "check"]),
]

env = dict(os.environ, PYTHONPATH=str(Path("src").resolve()), PYTHONUTF8="1")
log = Path("dispatch/M9/gates-latest.log")
lines = [f"# gates run at {datetime.now().astimezone().isoformat(timespec='seconds')} milestone={MILESTONE}"]
fails = []
for name, args in GATES:
    if SKIP_SUITE and name == "01-full-suite":
        lines.append(f"{name} skipped (--no-suite)")
        continue
    proc = subprocess.run([PY, "-X", "utf8", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)
    tail = ((proc.stdout or "") + (proc.stderr or "")).strip().splitlines()
    detail = " | ".join(tail[-3:])[:400]
    lines.append(f"{name} exit={proc.returncode} {detail}")
    print(f"{name} exit={proc.returncode}", flush=True)
    if proc.returncode != 0:
        fails.append((name, detail))
        print(f"  !! {detail}", flush=True)
log.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\nFAILED:" if fails else "\nALL GREEN")
for name, detail in fails:
    print(f"- {name}: {detail}")
