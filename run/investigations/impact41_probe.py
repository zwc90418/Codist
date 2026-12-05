import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(r"F:\codist")
AT = datetime.now().astimezone().isoformat(timespec="seconds")
env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "41", "--arch-rev", "46", "--base-prd-rev", "40", "--base-arch-rev", "46",
       "--level", "minor", "--summary", "probe", "--rationale", "probe",
       "--at", AT, "--decided-by", "supervisor", "--milestones", "M9",
       "--capability-ref", "operator@2026-11-27:unattended-M9#REQ142-delta", "--json"]
proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
out = proc.stdout or ""
print("exit", proc.returncode, "stdout bytes", len(out))
start, end = out.find("{"), out.rfind("}")
try:
    rec = json.loads(out[start:end + 1])
except Exception as exc:
    print("no json:", exc)
    print(out[-2000:])
    print((proc.stderr or "")[-2000:])
    raise SystemExit(1)
(ROOT / "run/investigations/impact41-probe-record.json").write_text(
    json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
cone = rec.get("cone") or {}
print("cone keys:", sorted(cone))
so = cone.get("second_order") or {}
print("second_order keys:", sorted(so))
for key, value in so.items():
    print(" ", key, json.dumps(value, ensure_ascii=False)[:300])
print("level:", rec.get("level"), "pair:", json.dumps(rec.get("pair"), ensure_ascii=False))
