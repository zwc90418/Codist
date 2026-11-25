"""Promote one `planned` supervisor module to `existing` in ARCH: bump, placeholder, debt, register, impact.

Usage:
    py -X utf8 dispatch/M9/arch_bump.py --module supervisor_reconcile --rev 37 \
        --title "M9a 施工：supervisor_reconcile 转正" --evidence "T03 已落盘 src/codist/supervisor_reconcile.py（<=400 行）与 tests/test_supervisor_loop.py 的 Reconcile 类" \
        --task T03 --extra "本版同时在 prose 里登记 dispatch.reconciled（REQ-172 的加性闭集）"
"""

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import arch_schema, impact_cone

ap = argparse.ArgumentParser()
ap.add_argument("--module", required=True)
ap.add_argument("--rev", type=int, required=True)
ap.add_argument("--title", required=True)
ap.add_argument("--evidence", required=True)
ap.add_argument("--task", required=True)
ap.add_argument("--extra", default="")
args = ap.parse_args()

AT = datetime.now().astimezone().isoformat(timespec="seconds")
DOC = Path("arch/ARCH-0001.md")
text = DOC.read_text(encoding="utf-8").replace("\r\n", "\n")
old_rev = args.rev - 1
if f'"revision": {args.rev},' in text:
    raise SystemExit(f"already rev{args.rev}")
if f'"revision": {old_rev},' not in text:
    raise SystemExit(f"rev{old_rev} not found")

extra = f"> 附加登记：{args.extra}\n\n" if args.extra else ""
note = f"""# ARCH-0001

## rev{args.rev} 变更说明（{args.title}）

> 触发：{args.evidence}，ARCH rev{old_rev} 仍把它记为 `planned`，`arch check` 因此报
> `W_ARCH_PLANNED_MATERIALIZED`（已落盘但 ARCH 未转正）。按「施工期告警、转正前禁止 register 与收口」
> 的口径，本版转正。

{extra}> 变更范围：**只动四处** —— ① `revision` **{old_rev} → {args.rev}**、`title` 跟版；
> ② 模块 `{args.module}` `status` `planned → existing`；
> ③ `confirmation` 按真实墙钟 `{AT}` 由 `supervisor` 凭
> `operator@2026-11-25:unattended-M9#ARCH{args.rev}` 代签；④ 追加本节变更说明。

> **不动的部分**：`prd` pin 仍 **rev40**；`components`、`layers`、层间边、`adrs`、`technology`、
> `build_buy`、`current_state`、`gaps`、`migrations`、`target_state` 与其余所有模块
> （除 `{args.module}` 外）**一字未改，零删除** —— 不命中四条 ARCH 禁区。

## rev{old_rev} 变更说明"""

text = text.replace(f"# ARCH-0001\n\n## rev{old_rev} 变更说明", note, 1)
text = text.replace(f'"revision": {old_rev},', f'"revision": {args.rev},', 1)
old_title = f'"title": "M9a 施工：'
start = text.find(old_title)
end = text.find('",', start)
if start < 0 or end < 0:
    raise SystemExit("title line not found")
text = text[:start] + f'"title": "{args.title}（rev{args.rev}）' + text[end:]

block_start = text.find(f'"id": "{args.module}"')
block_end = text.find("}", block_start)
segment = text[block_start:block_end]
if '"status": "planned"' not in segment:
    raise SystemExit(f"{args.module} is not planned: {segment}")
text = text[:block_start] + segment.replace('"status": "planned"', '"status": "existing"', 1) + text[block_end:]

conf_marker = '"capability_ref": "operator@2026-11-25:unattended-M9#ARCH'
ci = text.find(conf_marker)
if ci < 0:
    raise SystemExit("confirmation capability_ref not found")
line_end = text.find("\n", ci)
text = text[:ci] + f'"capability_ref": "operator@2026-11-25:unattended-M9#ARCH{args.rev}",' + text[line_end:]
ai = text.find('    "at": "', 0)
text = text[:ai] + f'    "at": "{AT}",' + text[text.find("\n", ai):]

# reason: replace the whole reason string of the confirmation block
ri = text.find('    "reason": "', text.find('"capability_ref": "operator@2026-11-25:unattended-M9#ARCH'))
if ri < 0:
    raise SystemExit("reason not found")
reason_end = text.find('"\n', ri + 16)
new_reason = ('    "reason": "M9a：' + args.module + ' 已落盘（' + args.evidence.replace('"', "'")
              + '），由 planned 转 existing。PRD pin 仍 rev40；其余模块、层、层间边、ADR、technology、'
              'build_buy、current_state、gaps、migrations、target_state 一字未改，零删除——不命中四条 ARCH 禁区。"')
text = text[:ri] + new_reason + text[reason_end:]
DOC.write_text(text, encoding="utf-8", newline="\n")

block, findings = arch_schema.parse(text)
if block is None or findings:
    raise SystemExit(f"parse failed: {findings}")
if block["revision"] != args.rev:
    raise SystemExit(f"revision is {block['revision']}")
planned = sum(1 for m in block["modules"] if m.get("status") == "planned")
digest = arch_schema.content_digest(block)
print("revision", block["revision"], "planned", planned, "digest", digest)

check = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "check", "arch/ARCH-0001.md"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
print("check exit", check.returncode, check.stdout.strip()[-200:])
if check.returncode != 0:
    raise SystemExit("arch check failed")

placeholder = {
    "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": args.rev},
    "at": AT,
    "created_by": "supervisor",
    "prompt": f"此处待开发：ARCH ARCH-0001 rev{args.rev} 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/ARCH-0001.rev{args.rev}.review.json，或在后续里程碑由机器化评审替代。",
    "reason": f"rev{args.rev} 只把已落盘的 {args.module} 由 planned 转 existing；PRD pin 仍 rev40，其余模块与层/边/ADR/technology 一字未改、零删除。独立复核并入 M9 收口前一次性 astra 批次。",
    "schema": "codist/placeholder@1",
    "target_milestone": "M9",
}
Path(f"reviews/ARCH-0001.rev{args.rev}.placeholder.json").write_text(
    json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

debt_path = Path("reviews/REVIEW-DEBT.json")
debt = json.loads(debt_path.read_text(encoding="utf-8"))
if not any(it["artifact"]["id"] == "ARCH-0001" and it["artifact"]["rev"] == args.rev for it in debt["items"]):
    debt["items"].append({
        "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": args.rev},
        "due": "2026-12-31",
        "owner": "supervisor",
        "reason": f"ARCH rev{args.rev}：{args.module} 由 planned 转 existing（{args.task} 已落盘）。占位文件 reviews/ARCH-0001.rev{args.rev}.placeholder.json；独立复核并入 M9 收口前一次性 astra 批次后销账。",
        "status": "placeholder",
        "target_milestone": "M9",
    })
    debt["updated_at"] = AT
    debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items", len(debt["items"]))

reg = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "register", "arch/ARCH-0001.md", "--root", "."],
                     capture_output=True, text=True, encoding="utf-8", errors="replace")
print(reg.stdout.strip()[-300:], reg.stderr.strip()[-200:])
if reg.returncode != 0:
    raise SystemExit("register failed")
reb = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "rebuild", "--root", "."],
                     capture_output=True, text=True, encoding="utf-8", errors="replace")
print(reb.stdout.strip()[-160:])

SET = ["supervisor_budget", "supervisor_config", "supervisor_loop", "supervisor_queue",
       "supervisor_reconcile", "supervisor_wake", "supervisor"]
record_cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
              "--prd-rev", "40", "--arch-rev", str(args.rev), "--level", "minor",
              "--summary", f"ARCH rev{args.rev}：{args.module} 由 planned 转 existing（状态位变更，无新增接口、无删除）",
              "--rationale", f"{args.task} 已落盘 {args.module}，ARCH rev{old_rev} 仍记 planned；本版只改 status 位与 confirmation，PRD pin 仍 rev40，"
                             "其余模块与层/层间边/ADR/technology 一字未改、零删除。按 PRD rev40 的 M9 候选集加宽 affected。",
              "--at", AT, "--decided-by", "supervisor",
              "--capability-ref", f"operator@2026-11-25:unattended-M9#ARCH{args.rev}",
              "--defenses", "dispatch/M9/impact35-defenses.json", "--json"]
proc = subprocess.run(record_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
if proc.returncode != 0:
    raise SystemExit("impact record failed: " + (proc.stderr or proc.stdout)[-400:])
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
a = record["affected"]
a["components"] = sorted(set(a["components"]) | {"supervisor"})
a["modules"] = sorted(set(a["modules"]) | set(SET))
a["drawings"] = sorted(set(a["drawings"]) | {"DRW-0025"})
print("affected:", json.dumps(a, ensure_ascii=False))
print("impact:", impact_cone.write_record(".", record).as_posix())
