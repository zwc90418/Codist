import collections
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.closure", "check", "--milestone", "M9", "--json"],
                      cwd=str(root), capture_output=True, text=True, encoding="utf-8",
                      env={"PYTHONPATH": str(root / "src"), "SYSTEMROOT": "C:\\WINDOWS"})
print("exit", proc.returncode)
err = proc.stderr or ""
Path(root / "run/investigations/m9_closure2.txt").write_text(err + "\n----STDOUT----\n" + (proc.stdout or ""), encoding="utf-8")
codes = collections.Counter(re.findall(r"(E_[A-Z0-9_]+):", err))
print("codes:", dict(codes))
other = [line for line in err.splitlines() if line.startswith("E_") and "MILESTONE_NOT_READY" not in line]
print("non-P2 error lines:", len(other))
for line in other[:12]:
    print("  ", line[:200])
p2 = re.findall(r"/items/(\d+): (\S+?)（P2）", err)
print("P2 items:", len(p2))
