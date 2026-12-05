import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import impact_cone  # noqa: E402

ROOT = Path(r"F:\codist")
REV = 46
AT = datetime.now().astimezone().isoformat(timespec="seconds")
cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "40", "--arch-rev", str(REV), "--level", "minor",
       "--summary", "ARCH rev46：ownership.py 棘轮例外去掉 M9 到期锚，降级为存量基线（上限与行数不变）",
       "--rationale", ("操作员 2026-11-26 选 A：该例外承诺 M9 前处理掉，但 M9 是最后里程碑，留着会让收口自爆；"
                       "改为与其余 45 个文件一致的存量基线。只改 ratchet.json 一个条目与基线 marker，"
                       "模块/层/层间边/ADR/technology 一字未改，PRD pin 仍 rev40。"),
       "--at", AT, "--decided-by", "supervisor", "--milestones", "M9",
       "--capability-ref", "operator@2026-11-26:unattended-M9#ARCH46-ratchet-A",
       "--defenses", "dispatch/M9/impact46-defenses.json", "--json"]
proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
print("impact exit", proc.returncode)
if proc.returncode != 0:
    raise SystemExit("impact record failed: " + (proc.stderr or proc.stdout)[-800:])
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
print("impact:", impact_cone.write_record(str(ROOT), record).as_posix())
plan = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.plan", "--write"],
                      capture_output=True, text=True, encoding="utf-8", errors="replace")
print("plan exit", plan.returncode, plan.stdout.strip()[-80:])
