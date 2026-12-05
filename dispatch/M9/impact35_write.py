"""Write the ARCH rev35 impact record: record() derives the cone, supervisor widens affected.

The PRD floor requires `affected` to cover PRD rev40's M9 candidate set; a status-only
ARCH revision derives an empty cone, so the supervisor declares the widening explicitly
("只能加宽").
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import impact_cone

AT = datetime.now().astimezone().isoformat(timespec="seconds")
SET = ["supervisor_budget", "supervisor_config", "supervisor_loop", "supervisor_queue",
       "supervisor_reconcile", "supervisor_wake"]
CMD = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "40", "--arch-rev", "35", "--level", "minor",
       "--summary", "ARCH rev35：supervisor 与 supervisor_config 由 planned 转 existing（模块状态位变更，无新增接口、无删除）",
       "--rationale",
       "supervisor/supervisor_config 两模块已落盘并带离线测试 tests/test_supervisor_budget.py，"
       "ARCH rev34 仍记 planned 导致已存在文件被判 E_ARCH_MODULE_UNMAPPED；本版只改 status 位与 confirmation，"
       "PRD pin 仍 rev40，其余 148 个模块与层/层间边/ADR/technology 一字未改、零删除。"
       "按 PRD rev40 的 M9 候选集（REQ-172…181 / AC-198…207）加宽 affected——只能加宽，不能低于候选集。",
       "--at", AT, "--decided-by", "supervisor",
       "--capability-ref", "operator@2026-11-25:unattended-M9#ARCH35",
       "--defenses", "dispatch/M9/impact35-defenses.json", "--json"]

proc = subprocess.run(CMD, capture_output=True, text=True, encoding="utf-8", errors="replace")
if proc.returncode != 0:
    raise SystemExit("record failed: " + (proc.stderr or proc.stdout)[-800:])
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])

affected = record["affected"]
print("derived affected:", json.dumps(affected, ensure_ascii=False))
affected["components"] = sorted(set(affected["components"]) | {"supervisor"})
affected["modules"] = sorted(set(affected["modules"]) | set(SET) | {"supervisor"})
affected["drawings"] = sorted(set(affected["drawings"]) | {"DRW-0025"})
affected["milestones"] = sorted(set(affected["milestones"]))
print("declared affected:", json.dumps(affected, ensure_ascii=False))

path = impact_cone.write_record(".", record)
print("written:", Path(path).as_posix())
print("revision:", record["revision"], "pair:", record["pair"])
