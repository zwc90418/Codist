"""Write the ARCH rev36 impact record (same widening rule as rev35)."""

import json
import subprocess
import sys
from datetime import datetime

from codist import impact_cone

AT = datetime.now().astimezone().isoformat(timespec="seconds")
SET = ["supervisor_budget", "supervisor_config", "supervisor_loop", "supervisor_queue",
       "supervisor_reconcile", "supervisor_wake"]
CMD = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "40", "--arch-rev", "36", "--level", "minor",
       "--summary", "ARCH rev36：supervisor_loop 由 planned 转 existing（状态位变更，无新增接口、无删除）",
       "--rationale",
       "T02 已把 supervisor_loop.py（397 行）与 test_supervisor_loop.py 落盘，ARCH rev35 仍记 planned 导致 "
       "arch check 报 W_ARCH_PLANNED_MATERIALIZED；本版只改 status 位与 confirmation，PRD pin 仍 rev40，"
       "其余 149 个模块与层/层间边/ADR/technology 一字未改、零删除。"
       "按 PRD rev40 的 M9 候选集（REQ-172…181 / AC-198…207）加宽 affected——只能加宽，不能低于候选集。",
       "--at", AT, "--decided-by", "supervisor",
       "--capability-ref", "operator@2026-11-25:unattended-M9#ARCH36",
       "--defenses", "dispatch/M9/impact35-defenses.json", "--json"]

proc = subprocess.run(CMD, capture_output=True, text=True, encoding="utf-8", errors="replace")
if proc.returncode != 0:
    raise SystemExit("record failed: " + (proc.stderr or proc.stdout)[-600:])
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
a = record["affected"]
a["components"] = sorted(set(a["components"]) | {"supervisor"})
a["modules"] = sorted(set(a["modules"]) | set(SET) | {"supervisor"})
a["drawings"] = sorted(set(a["drawings"]) | {"DRW-0025"})
print("declared affected:", json.dumps(a, ensure_ascii=False))
print("written:", impact_cone.write_record(".", record).as_posix())
