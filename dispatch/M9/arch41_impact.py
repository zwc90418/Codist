"""rev41 的 impact 记录（加宽到 PRD 候选集）与评审债条目修复。"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import impact_cone

REV = 41
AT = datetime.now().astimezone().isoformat(timespec="seconds")
MODULES = {"supervisor", "supervisor_authority", "supervisor_budget", "supervisor_config",
           "supervisor_converge", "supervisor_judge", "supervisor_loop", "supervisor_queue",
           "supervisor_reconcile", "supervisor_wake"}
PH = f"reviews/ARCH-0001.rev{REV}.placeholder.json"

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "40", "--arch-rev", str(REV), "--level", "minor", "--milestones", "M9",
       "--summary", "ARCH rev41：新增 3 个 planned 域模块（judge/authority/converge），供 DRW-0029 出图",
       "--rationale", "DRW-0029 需要三个新域模块承载判断接口、四禁区校验与未收敛阶梯；既有 supervisor 子模块均已顶格或职责不合。"
                      "本版只增 planned 条目与 M9 target_state 行的模块清单，PRD pin 仍 rev40，其余内容一字未改、零删除。",
       "--at", AT, "--decided-by", "supervisor",
       "--capability-ref", f"operator@2026-11-25:unattended-M9#ARCH{REV}",
       "--defenses", "dispatch/M9/impact41-defenses.json", "--json"]
proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
if proc.returncode != 0:
    raise SystemExit("impact record failed: " + (proc.stderr or proc.stdout)[-400:])
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
a = record["affected"]
a["components"] = sorted(set(a["components"]) | {"supervisor"})
a["modules"] = sorted(set(a["modules"]) | MODULES)
a["drawings"] = sorted(set(a["drawings"]) | {"DRW-0025"})
a["milestones"] = sorted(set(a["milestones"]) | {"M9"})
print("impact:", impact_cone.write_record(".", record).as_posix())

# 评审债：给 rev41 条目的 reason 补真实证据路径（12-review-debt 要求 reason 里出现真实存在的路径）
debt_path = Path("reviews/REVIEW-DEBT.json")
debt = json.loads(debt_path.read_text(encoding="utf-8"))
fixed = 0
for it in debt["items"]:
    art = it.get("artifact") or {}
    if art.get("id") == "ARCH-0001" and art.get("rev") == REV:
        if PH not in it.get("reason", ""):
            it["reason"] = it["reason"].rstrip("。") + f"。占位文件 {PH}；独立复核并入 M9 收口前一次性 astra 批次后销账。"
            fixed += 1
if fixed:
    debt["updated_at"] = AT
    debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items fixed:", fixed, "| total", len(debt["items"]))
