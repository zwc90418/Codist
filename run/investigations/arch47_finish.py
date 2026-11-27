"""ARCH rev47 收尾：placeholder + debt + register + rebuild + impact + plan + arch check."""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import arch_schema, impact_cone, review_placeholder  # noqa: E402

ROOT = Path(r"F:\codist")
REV = 47
AT = datetime.now().astimezone().replace(microsecond=0).isoformat()
env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}

block, findings = arch_schema.parse((ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8"))
assert block is not None and not findings, findings
assert block["revision"] == REV, block["revision"]
digest = arch_schema.content_digest(block)
print("revision", REV, "digest", digest[:16])

placeholder = review_placeholder.make_placeholder(
    "arch", "ARCH-0001", REV, digest,
    reason=("rev47 是纯钉版：只把 ARCH.prd 从 rev40 换到 rev43（REQ-142 前报口径 + AC-167/c11），"
            "模块/层/边/ADR/technology/ratchet 基线零改动。"),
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
        "reason": (f"ARCH rev{REV} 纯钉版占位：reviews/ARCH-0001.rev{REV}.placeholder.json；"
                   "独立复核并入 M9 收口前 astra 批次后销账。"),
    })
    debt["updated_at"] = AT
    debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items", len(debt["items"]))


def run(*args):
    proc = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=env)
    return proc


reg = run("-m", "codist.arch", "register", "arch/ARCH-0001.md", "--root", ".")
print("register exit", reg.returncode)
print((reg.stdout or "")[-800:])
if reg.returncode != 0:
    print((reg.stderr or "")[-600:], file=sys.stderr)
    raise SystemExit("register failed")
reb = run("-m", "codist.arch", "rebuild", "--root", ".")
print("rebuild exit", reb.returncode, (reb.stdout or "").strip()[-120:])

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", "43", "--arch-rev", str(REV), "--base-prd-rev", "43", "--base-arch-rev", "46",
       "--level", "none",
       "--summary", "ARCH rev47：纯钉版，只把 ARCH 钉住的 PRD 从 rev40 换到 rev43（模块/层/边/ADR/technology 零改动）",
       "--rationale", "PRD 升到 rev43 后 arch check 报 E_ARCH_PRD_NOT_LATEST；按既有纯钉版先例只挪 pin，不动架构面。",
       "--at", AT, "--decided-by", "supervisor", "--milestones", "M9",
       "--capability-ref", "operator@2026-11-27:unattended-M9#REQ142-delta",
       "--defenses", "dispatch/M9/impact47-defenses.json", "--json"]
proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("impact exit", proc.returncode)
if proc.returncode != 0:
    print((proc.stdout or "")[-1500:])
    print((proc.stderr or "")[-800:], file=sys.stderr)
else:
    record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
    print("impact:", impact_cone.write_record(str(ROOT), record).relative_to(ROOT).as_posix())
plan = run("-m", "codist.plan", "--write")
print("plan exit", plan.returncode, (plan.stdout or "").strip()[-80:])
check = run("-m", "codist.arch", "check", "arch/ARCH-0001.md", "--root", ".", "--json")
print("arch check exit", check.returncode)
print((check.stdout or "")[:800])
