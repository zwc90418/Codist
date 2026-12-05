"""ARCH rev41 收尾：placeholder + 评审债 + register + rebuild + impact 记录。

与 arch_finish.py 的区别只有语义：rev41 是**新增 planned 模块**（无落盘文件），不是 planned→existing 转正。
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import arch_schema, impact_cone

REV = 41
MODULES = ["supervisor_authority", "supervisor_converge", "supervisor_judge"]
AT = datetime.now().astimezone().isoformat(timespec="seconds")

block, findings = arch_schema.parse(Path("arch/ARCH-0001.md").read_text(encoding="utf-8"))
if block is None or findings:
    raise SystemExit(f"parse failed: {findings}")
if block["revision"] != REV:
    raise SystemExit(f"revision is {block['revision']}, expected {REV}")
digest = arch_schema.content_digest(block)
print("revision", REV, "planned", sum(1 for m in block["modules"] if m.get("status") == "planned"), "digest", digest)

check = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "check", "arch/ARCH-0001.md"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
print("check exit", check.returncode, "|", check.stdout.strip()[-140:])
if check.returncode != 0:
    raise SystemExit("arch check failed")

REASON = (
    "rev41 新增三个 planned 域模块 supervisor_judge / supervisor_authority / supervisor_converge"
    "（DRW-0029 的前件，文件尚未落盘）；PRD pin 仍 rev40，其余模块状态与层/边/ADR/technology 一字未改、零删除。"
    "独立复核并入 M9 收口前一次性 astra 批次。"
)

ph = Path(f"reviews/ARCH-0001.rev{REV}.placeholder.json")
ph.write_text(json.dumps({
    "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": REV},
    "at": AT,
    "created_by": "supervisor",
    "prompt": (
        f"此处待开发：ARCH ARCH-0001 rev{REV} 尚未评审。当前为占位，需要一次人工评审，由督导组织；"
        f"评审结论落 reviews/ARCH-0001.rev{REV}.review.json，或在后续里程碑由机器化评审替代。"
    ),
    "reason": REASON,
    "schema": "codist/placeholder@1",
    "target_milestone": "M9",
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

debt_path = Path("reviews/REVIEW-DEBT.json")
debt = json.loads(debt_path.read_text(encoding="utf-8"))
if not any(it["artifact"]["id"] == "ARCH-0001" and it["artifact"]["rev"] == REV for it in debt["items"]):
    debt["items"].append({
        "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": REV},
        "due": "2026-12-31",
        "owner": "supervisor",
        "reason": REASON,
        "status": "placeholder",
        "target_milestone": "M9",
    })
    debt["updated_at"] = AT
    debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items", len(debt["items"]), "outstanding", sum(1 for it in debt["items"] if it.get("status") != "reviewed"))

reg = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "register", "arch/ARCH-0001.md", "--root", "."],
                     capture_output=True, text=True, encoding="utf-8", errors="replace")
print(reg.stdout.strip()[-240:])
if reg.returncode != 0:
    raise SystemExit("register failed: " + reg.stderr[-300:])
subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "rebuild", "--root", "."], check=True,
               capture_output=True)

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "40", "--arch-rev", str(REV), "--level", "minor",
       "--summary", "ARCH rev41：新增 3 个 planned 域模块（judge/authority/converge），供 DRW-0029 出图",
       "--rationale", "DRW-0029 需要三个新域模块承载判断接口、四禁区校验与未收敛阶梯；既有 supervisor 子模块均已顶格或职责不合。"
                      "本版只增 planned 条目与 M9 target_state 行的模块清单，PRD pin 仍 rev40，其余内容一字未改、零删除。",
       "--at", AT, "--decided-by", "supervisor",
       "--capability-ref", f"operator@2026-11-25:unattended-M9#ARCH{REV}",
       "--defenses", "dispatch/M9/impact35-defenses.json", "--json"]
proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
if proc.returncode != 0:
    raise SystemExit("impact record failed: " + (proc.stderr or proc.stdout)[-400:])
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
a = record["affected"]
a["components"] = sorted(set(a["components"]) | {"supervisor"})
a["modules"] = sorted(set(a["modules"]) | set(MODULES) | {"supervisor", "supervisor_budget", "supervisor_config",
                                                          "supervisor_loop", "supervisor_queue",
                                                          "supervisor_reconcile", "supervisor_wake"})
a["drawings"] = sorted(set(a["drawings"]) | {"DRW-0025"})
print("impact:", impact_cone.write_record(".", record).as_posix())
