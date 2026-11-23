import subprocess
import sys

GATES = [
    ("02 prd", ["-m", "codist.prd", "check", "prd/PRD-0001.md"]),
    ("03 sources", ["-m", "codist.sources", "check"]),
    ("04 claims", ["-m", "codist.claims", "check"]),
    ("05 arch", ["-m", "codist.arch", "check", "arch/ARCH-0001.md"]),
    ("06 milestones", ["-m", "codist.milestones", "check"]),
    ("07a impact", ["-m", "codist.impact", "check"]),
    ("07b cone", ["-m", "codist.impact_cone", "check"]),
    ("08 doctor", ["-m", "codist.doctor"]),
    ("10 plan", ["-m", "codist.plan", "--check"]),
    ("11a portability", ["-m", "codist.portability", "check", "--all"]),
    ("11b ledger", ["-m", "codist.ledger", "verify", "--full"]),
    ("12 review debt", ["-m", "codist.review_debt", "check"]),
]

for name, args in GATES:
    result = subprocess.run([sys.executable, "-X", "utf8", *args], capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    tail = (result.stdout + result.stderr).strip().splitlines()
    print(f"{name:16s} exit={result.returncode}  {tail[-1][:150] if tail else ''}")
