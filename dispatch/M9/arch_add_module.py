"""ARCH 增模块（不只转正）的完整收尾：改机器块 → 插变更说明 → check → 占位+债 → register → impact。

与 arch_bump.py（转正 planned→existing）互补：本脚本用于**新增** planned 模块。

用法：
  py -X utf8 dispatch/M9/arch_add_module.py --rev 42 --modules ledger_query \
      --component ledger --layer service \
      --title "M9b 规划：新增 ledger_query 模块（rev42）" \
      --section-file dispatch/M9/arch42-section.md \
      --section-heading "M9b 规划：新增 ledger_query 模块" \
      --planned-from 15 --planned-to 16 \
      --summary "..." --rationale "..." --defenses dispatch/M9/impact41-defenses.json

翻车教训（rev41 两次）：
1. `impact_cone record` 对段落级变化（如 modules）要求 `--milestones` 明确点名，否则在写出前就失败；
2. `--defenses` 不能复用上一版的文件（正文会与版本不符）；
3. `record --write` 撞名会生成 `.r2.json`/`.r3.json`，所以这里先 `--json` 干算、加宽后一次写盘。
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import arch_schema, impact_cone

ap = argparse.ArgumentParser()
ap.add_argument("--rev", type=int, required=True)
ap.add_argument("--modules", required=True, help="逗号分隔的新模块 id（全部 planned）")
ap.add_argument("--component", required=True)
ap.add_argument("--layer", required=True)
ap.add_argument("--title", required=True)
ap.add_argument("--section-file", required=True)
ap.add_argument("--section-heading", required=True)
ap.add_argument("--planned-from", type=int, required=True)
ap.add_argument("--planned-to", type=int, required=True)
ap.add_argument("--summary", required=True)
ap.add_argument("--rationale", required=True)
ap.add_argument("--defenses", required=True)
ap.add_argument("--prd-rev", type=int, default=40)
ap.add_argument("--no-register", action="store_true")
args = ap.parse_args()

ARCH = Path("arch/ARCH-0001.md")
NEW = [x.strip() for x in args.modules.split(",") if x.strip()]
AT = datetime.now().astimezone().isoformat(timespec="seconds")

text = ARCH.read_text(encoding="utf-8")
block, findings = arch_schema.parse(text)
if block is None or findings:
    raise SystemExit(f"parse failed: {findings}")
if block["revision"] != args.rev:
    raise SystemExit(f"revision is {block['revision']}, expected {args.rev}")
have = {m["id"] for m in block["modules"]}
dupes = [m for m in NEW if m in have]
if dupes:
    raise SystemExit(f"modules already present: {dupes}")

block["modules"] = list(block["modules"]) + [
    {"id": mid, "component": args.component, "layer": args.layer, "status": "planned"} for mid in NEW
]
block["revision"] = args.rev
block["title"] = args.title
reason = (
    f"rev{args.rev} 新增 planned 模块 {', '.join(NEW)}（{args.layer}，component={args.component}），"
    f"文件尚未落盘；PRD pin 仍 rev{args.prd_rev}，其余模块状态与层/边/ADR/technology 一字未改、零删除。"
    "独立复核并入 M9 收口前一次性 astra 批次。"
)
block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": f"operator@2026-11-25:unattended-M9#ARCH{args.rev}",
    "reason": reason,
}
m9 = [row for row in block["target_state"] if row.get("id") == "M9"]
if len(m9) != 1:
    raise SystemExit("M9 target_state row not unique")
row = m9[0]
row["modules"] = list(row["modules"]) + [m for m in NEW if m not in row["modules"]]
old_stmt = f"{args.planned_from} 个规划模块收口前全部转正为 existing。"
if old_stmt not in row["statement"]:
    raise SystemExit(f"statement anchor missing: {old_stmt}")
row["statement"] = row["statement"].replace(
    old_stmt, f"{args.planned_to} 个规划模块收口前全部转正为 existing。")

m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
text = text[: m.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[m.end(1) :]

section = Path(args.section_file).read_text(encoding="utf-8").rstrip("\n")
heading = f"## rev{args.rev} 变更说明（{args.section_heading}）\n\n"
anchor = f"## rev{args.rev - 1} 变更说明"
idx = text.index(anchor)
text = text[:idx] + heading + section + "\n\n" + text[idx:]
ARCH.write_text(text, encoding="utf-8", newline="\n")
print(f"rev{args.rev} written; modules {len(block['modules'])}; planned",
      sum(1 for x in block["modules"] if x["status"] == "planned"))

check = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "check", "arch/ARCH-0001.md"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
print("arch check exit", check.returncode, "|", (check.stdout or "").strip()[-120:])
if check.returncode != 0:
    raise SystemExit("arch check failed")

block2, _ = arch_schema.parse(ARCH.read_text(encoding="utf-8"))
digest = arch_schema.content_digest(block2)
PH = f"reviews/ARCH-0001.rev{args.rev}.placeholder.json"
Path(PH).write_text(json.dumps({
    "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": args.rev},
    "at": AT,
    "created_by": "supervisor",
    "prompt": (f"此处待开发：ARCH ARCH-0001 rev{args.rev} 尚未评审。当前为占位，需要一次人工评审，由督导组织；"
               f"评审结论落 reviews/ARCH-0001.rev{args.rev}.review.json，或在后续里程碑由机器化评审替代。"),
    "reason": reason + f"。占位文件 {PH}。",
    "schema": "codist/placeholder@1",
    "target_milestone": "M9",
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

debt_path = Path("reviews/REVIEW-DEBT.json")
debt = json.loads(debt_path.read_text(encoding="utf-8"))
if not any(it["artifact"]["id"] == "ARCH-0001" and it["artifact"]["rev"] == args.rev for it in debt["items"]):
    debt["items"].append({
        "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": args.rev},
        "due": "2026-12-31",
        "owner": "supervisor",
        "reason": reason + f"。占位文件 {PH}；独立复核并入 M9 收口前一次性 astra 批次后销账。",
        "status": "placeholder",
        "target_milestone": "M9",
    })
    debt["updated_at"] = AT
    debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items", len(debt["items"]))

if not args.no_register:
    reg = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "register",
                          "arch/ARCH-0001.md", "--root", "."],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    print((reg.stdout or "").strip()[-200:])
    if reg.returncode != 0:
        raise SystemExit("register failed: " + (reg.stderr or "")[-300:])
    subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "rebuild", "--root", "."],
                   check=True, capture_output=True)

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", str(args.prd_rev), "--arch-rev", str(args.rev), "--level", "minor", "--milestones", "M9",
       "--summary", args.summary, "--rationale", args.rationale, "--at", AT, "--decided-by", "supervisor",
       "--capability-ref", f"operator@2026-11-25:unattended-M9#ARCH{args.rev}",
       "--defenses", args.defenses, "--json"]
proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
if proc.returncode != 0:
    raise SystemExit("impact record failed: " + (proc.stderr or proc.stdout)[-400:])
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
a = record["affected"]
prev_path = Path(f"arch/impacts/PRD-0001.rev{args.prd_rev}__ARCH-0001.rev{args.rev - 1}.json")
if prev_path.is_file():
    prev = json.loads(prev_path.read_text(encoding="utf-8"))["affected"]
    for key in ("components", "modules", "drawings", "milestones"):
        a[key] = sorted(set(a.get(key, [])) | set(prev.get(key, [])))
a["modules"] = sorted(set(a["modules"]) | set(NEW))
a["components"] = sorted(set(a["components"]) | {args.component})
a["milestones"] = sorted(set(a["milestones"]) | {"M9"})
print("impact:", impact_cone.write_record(".", record).as_posix())

subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.plan", "--write"], check=True, capture_output=True)
print("plan written")
