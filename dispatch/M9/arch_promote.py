"""ARCH 把某个 planned 模块转正为 existing（一段式：顶版 + 转正 + 章节 + 占位 + 登记 + impact）。

用法：
  py -X utf8 dispatch/M9/arch_promote.py --rev 43 --module ledger_query \
      --title "M9b 施工：ledger_query 转正为 existing" \
      --evidence "DRW-0026/T01 已落盘 src/codist/ledger_query.py（392 行）与 tests/test_ledger_query.py（575 行）" \
      --defenses dispatch/M9/impact43-defenses.json
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import arch_schema, impact_cone, review_placeholder

ap = argparse.ArgumentParser()
ap.add_argument("--rev", type=int, required=True)
ap.add_argument("--module", required=True)
ap.add_argument("--title", required=True)
ap.add_argument("--evidence", required=True)
ap.add_argument("--defenses", required=True)
ap.add_argument("--prd-rev", type=int, default=40)
ap.add_argument("--summary", default=None)
ap.add_argument("--rationale", default=None)
args = ap.parse_args()

ARCH = Path("arch/ARCH-0001.md")
AT = datetime.now().astimezone().isoformat(timespec="seconds")
text = ARCH.read_text(encoding="utf-8")
block, findings = arch_schema.parse(text)
if block is None or findings:
    raise SystemExit(f"parse failed: {findings}")
if block["revision"] != args.rev - 1:
    raise SystemExit(f"revision is {block['revision']}, expected {args.rev - 1}")
mods = {m["id"]: m for m in block["modules"]}
if args.module not in mods:
    raise SystemExit(f"module missing: {args.module}")
if mods[args.module].get("status") != "planned":
    raise SystemExit(f"{args.module} is {mods[args.module].get('status')}")

for m in block["modules"]:
    if m["id"] == args.module:
        m["status"] = "existing"
block["revision"] = args.rev
block["title"] = args.title
block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": f"operator@2026-11-25:unattended-M9#ARCH{args.rev}",
    "reason": (
        f"M9b：{args.module} 已落盘（{args.evidence}），由 planned 转 existing。PRD pin 仍 rev{args.prd_rev}；"
        "其余模块、层、层间边、ADR、technology、build_buy、current_state、gaps、migrations、target_state "
        "一字未改，零删除——不命中四条 ARCH 禁区。"
    ),
}

m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
text = text[: m.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[m.end(1) :]

section = f"""## rev{args.rev} 变更说明（{args.title}）

> 触发：{args.evidence}；ARCH rev{args.rev - 1} 仍把它记为 `planned`，`arch check` 因此报 `W_ARCH_PLANNED_MATERIALIZED`。
> 按「施工期告警、转正前禁止 register 与收口」的口径，本版转正。

> 变更范围：**只动四处** —— ① `revision` **{args.rev - 1} → {args.rev}**、`title` 跟版；
> ② 模块 `{args.module}` `status` `planned → existing`；
> ③ `confirmation` 按真实墙钟 `{AT}` 由 `supervisor` 凭 `operator@2026-11-25:unattended-M9#ARCH{args.rev}` 代签；
> ④ 追加本节变更说明。

> **不动的部分**：`prd` pin 仍 **rev{args.prd_rev}**；`components`、`layers`、层间边、`adrs`、`technology`、
> `build_buy`、`current_state`、`gaps`、`migrations`、`target_state` 与其余所有模块（除 `{args.module}` 外）
> **一字未改，零删除** —— 不命中四条 ARCH 禁区。

"""
anchor = f"## rev{args.rev - 1} 变更说明"
idx = text.index(anchor)
text = text[:idx] + section + text[idx:]
ARCH.write_text(text, encoding="utf-8", newline="\n")
print(f"rev{args.rev} written; planned", sum(1 for x in block["modules"] if x["status"] == "planned"))

check = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "check", "arch/ARCH-0001.md"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
print("arch check exit", check.returncode, "|", (check.stdout or "").strip()[-140:])
if check.returncode != 0:
    raise SystemExit("arch check failed")

block2, _ = arch_schema.parse(ARCH.read_text(encoding="utf-8"))
digest = arch_schema.content_digest(block2)
reason = block2["confirmation"]["reason"] + f"。占位文件 reviews/ARCH-0001.rev{args.rev}.placeholder.json。"
ph_path = review_placeholder.placeholder_path(".", "ARCH-0001", args.rev)
ph_path.write_text(json.dumps(review_placeholder.make_placeholder(
    "arch", "ARCH-0001", args.rev, digest,
    reason=reason, target_milestone="M9", created_by="supervisor", at=AT,
), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

debt_path = Path("reviews/REVIEW-DEBT.json")
debt = json.loads(debt_path.read_text(encoding="utf-8"))
if not any(it["artifact"]["id"] == "ARCH-0001" and it["artifact"]["rev"] == args.rev for it in debt["items"]):
    debt["items"].append({
        "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": args.rev},
        "due": "2026-12-31",
        "owner": "supervisor",
        "reason": reason + "独立复核并入 M9 收口前一次性 astra 批次后销账。",
        "status": "placeholder",
        "target_milestone": "M9",
    })
    debt["updated_at"] = AT
    debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items", len(debt["items"]))

reg = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "register",
                      "arch/ARCH-0001.md", "--root", "."],
                     capture_output=True, text=True, encoding="utf-8", errors="replace")
print((reg.stdout or "").strip()[-200:])
if reg.returncode != 0:
    raise SystemExit("register failed: " + (reg.stderr or "")[-300:])
subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "rebuild", "--root", "."],
               check=True, capture_output=True)

summary = args.summary or f"ARCH rev{args.rev}：{args.module} 由 planned 转 existing（{args.evidence}）"
rationale = args.rationale or (
    f"{args.evidence}；本版只改 status 位与 confirmation，PRD pin 仍 rev{args.prd_rev}，"
    "其余模块与层/边/ADR/technology 一字未改、零删除。"
)
cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", str(args.prd_rev), "--arch-rev", str(args.rev), "--level", "minor", "--milestones", "M9",
       "--summary", summary, "--rationale", rationale, "--at", AT, "--decided-by", "supervisor",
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
a["modules"] = sorted(set(a["modules"]) | {args.module})
a["milestones"] = sorted(set(a["milestones"]) | {"M9"})
print("impact:", impact_cone.write_record(".", record).as_posix())

subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.plan", "--write"], check=True, capture_output=True)
print("plan written")
