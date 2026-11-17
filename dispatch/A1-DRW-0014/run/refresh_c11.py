from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "dispatch" / "A1-DRW-0014" / "run" / "dryrun"
SUMMARY = OUT / "summary.json"
CMD = "{python} -m codist.drawing check --stage list drawings/DRW-0014.md"

env = dict(os.environ, PYTHONPATH="src", PYTHONIOENCODING="utf-8")
completed = subprocess.run(
    CMD.replace("{python}", sys.executable), cwd=ROOT, env=env,
    capture_output=True, text=True, encoding="utf-8", errors="replace",
)
body = (completed.stdout or "") + (completed.stderr or "")
(OUT / "38-T08-C-11.out").write_text(
    "$ " + CMD + "\n" + f"[exit {completed.returncode}]\n" + body,
    encoding="utf-8", newline="\n",
)
rows = json.loads(SUMMARY.read_text(encoding="utf-8-sig"))
for row in rows:
    if row["run"] == "C-11":
        row["exit"] = completed.returncode
        row["tail"] = body.strip().splitlines()[-3:]
SUMMARY.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8", newline="\n")
print("C-11 exit", completed.returncode, "body", body.strip().splitlines()[:4])
