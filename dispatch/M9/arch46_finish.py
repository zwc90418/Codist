"""ARCH rev46 收尾：placeholder + debt + register + rebuild + impact + plan。"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import arch_schema, impact_cone, review_placeholder  # noqa: E402

ROOT = Path(r"F:\codist")
REV = 46
AT = datetime.now().astimezone().isoformat(timespec="seconds")
MODULE = "ratchet"
TASK = "ARCH46-ratchet-A"

block, findings = arch_schema.parse((ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8"))
if block is None or findings:
    raise SystemExit(f"parse failed: {findings}")
if block["revision"] != REV:
    raise SystemExit(f"revision is {block['revision']}, expected {REV}")
digest = arch_schema.content_digest(block)
print("revision", REV, "digest", digest[:16])

placeholder = review_placeholder.make_placeholder(
    "arch", "ARCH-0001", REV, digest,
    reason=("rev46 只把 arch/ratchet.json 里 src/codist/ownership.py 的到期锚去掉、上限与 owner 不变，"
            "并按协议换基线快照；PRD pin 仍 rev40，模块/层/边/ADR/technology 一字未改。"),
    target_milestone="M9", created_by="supervisor", at=AT,
)
(ROOT / f"reviews/ARCH-0001.rev{REV}.placeholder.json").write_text(
    json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

debt_path = ROOT / "reviews/REVIEW-DEBT.json"
debt = json.loads(debt_path.read_text(encoding="utf-8-sig"))
if not any(it["artifact"]["id"] == "ARCH-0001" and it["artifact"]["rev"] == REV for it in debt["items"]):
    debt["items"].append({
        "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": REV},
        "due": "2026-12-31", "owner": "supervisor", "status": "placeholder", "target_milestone": "M9",
        "reason": (f"ARCH rev{REV}：ownership.py 棘轮例外降级为存量基线（操作员 A 决议）。"
                   f"占位文件 reviews/ARCH-0001.rev{REV}.placeholder.json；独立复核并入 M9 收口前一次性 astra 批次后销账。"),
    })
    debt["updated_at"] = AT
    debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items", len(debt["items"]), "outstanding", sum(1 for it in debt["items"] if it.get("status") != "reviewed"))

run = lambda *a: subprocess.run([sys.executable, "-X", "utf8", *a], capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
reg = run("-m", "codist.arch", "register", "arch/ARCH-0001.md", "--root", ".")
print("register exit", reg.returncode, reg.stdout.strip()[-200:])
if reg.returncode != 0:
    raise SystemExit("register failed: " + (reg.stderr or reg.stdout)[-400:])
reb = run("-m", "codist.arch", "rebuild", "--root", ".")
print("rebuild exit", reb.returncode)

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "40", "--arch-rev", str(REV), "--level", "patch",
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
    raise SystemExit("impact record failed: " + (proc.stderr or proc.stdout)[-600:])
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
print("impact:", impact_cone.write_record(str(ROOT), record).as_posix())
plan = run("-m", "codist.plan", "--write")
print("plan exit", plan.returncode, plan.stdout.strip()[-80:])
