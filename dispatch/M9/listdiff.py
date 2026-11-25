"""Diff drawing-check findings before/after ARCH rev35 (read-only)."""

import collections
import json
import re
import subprocess
import sys
from pathlib import Path

before_text = Path("dispatch/DRW-0025/list-after.txt").read_text(encoding="utf-8", errors="replace")
before = collections.Counter(m.group(1) for m in re.finditer(r"^(E_[A-Z0-9_]+|W_[A-Z0-9_]+)", before_text, re.M))
print("before:", dict(before), "lines:", len(before_text.splitlines()))

proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.drawing", "check",
                       "drawings/DRW-0025.md", "--stage", "list", "--root", ".", "--json"],
                      capture_output=True, text=True, encoding="utf-8", errors="replace")
raw = proc.stdout.strip()
start = raw.find("[") if raw.lstrip().startswith("[") else raw.find("{")
data = json.loads(raw[start:]) if start >= 0 else []
findings = data if isinstance(data, list) else data.get("findings", [])
after = collections.Counter(f["code"] for f in findings)
print("after :", dict(after), "exit:", proc.returncode)
print("--- new codes ---")
for code, count in (after - before).items():
    print(code, count)
for f in findings:
    if f["code"] not in before:
        print(" ", f["code"], f["path"], f["message"][:150])
