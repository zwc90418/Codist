"""ARCH rev47：supervisor_preview 转正为 existing，并把 PRD pin 从 rev40 换到 rev43。

两件事合成一版：
1. `arch check` 报 E_ARCH_PRD_NOT_LATEST（PRD 已 rev43，ARCH 仍钉 rev40）；
2. `arch register` 报 E_ARCH_MODULE_UNMAPPED（src/codist/supervisor_preview.py 已落盘，ARCH 仍标 planned）。
都是「ARCH 与事实脱节」，所以合成一次纯账实对齐版本，模块/层/层间边/ADR/technology/target_state 一字未改。
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import arch_schema, impact_cone, review_placeholder  # noqa: E402

ROOT = Path(r"F:\codist")
ARCH = ROOT / "arch/ARCH-0001.md"
REV, OF = 47, 46
NOW = datetime.now().astimezone().replace(microsecond=0)
AT = NOW.isoformat()
PRD_REV = 43
PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
REF = "operator@2026-11-27:unattended-M9#REQ142-delta"
MODULE = "supervisor_preview"
env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}

text = ARCH.read_text(encoding="utf-8")
block, findings = arch_schema.parse(text)
assert block is not None and not findings, findings
assert block["revision"] == OF, block["revision"]
mods = {m["id"]: m for m in block["modules"]}
assert mods[MODULE]["status"] == "planned", mods[MODULE]
mods[MODULE]["status"] = "existing"
block["revision"] = REV
block["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": REF,
    "reason": (
        f"账实对齐：① 模块 {MODULE} 已落盘（T01 交付 src/codist/{MODULE}.py 与离线用例），按"
        "「施工期告警、转正前禁止 register 与收口」的口径由 planned 转 existing；"
        f"② ARCH 钉住的 PRD 从 rev40 换到 rev{PRD_REV}（REQ-142 的 delta 前报口径 + AC-167/c11）。"
        "其余模块、层、层间边、ADR、technology、build_buy、current_state、gaps、migrations、target_state 一字未改，零删除。"
    ),
}
match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
text = text[: match.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[match.end(1):]
section = (
    f"## rev{REV} 变更说明（账实对齐：{MODULE} 转正 + PRD pin 换到 rev{PRD_REV}）\n\n"
    f"> 触发：`codist.arch check` 报 `E_ARCH_PRD_NOT_LATEST`（PRD 已登记 rev{PRD_REV}），"
    f"`codist.arch register` 报 `E_ARCH_MODULE_UNMAPPED`（src/codist/{MODULE}.py 已落盘却仍标 planned）。\n\n"
    f"> 变更范围：**只有五处** —— ① `revision` **{OF} → {REV}**；② 模块 `{MODULE}` `status` `planned → existing`；"
    f"③ 机器块 `prd` 换到 rev{PRD_REV} 的 `{{id,rev,hash}}`；④ `confirmation` 按真实墙钟 `{AT}` 重签；⑤ 本节说明。\n\n"
    "> **不动的部分**：`components`、`layers`、层间边、`adrs`、`technology`、`build_buy`、`current_state`、"
    "`gaps`、`migrations`、`target_state` 与其余 154 个模块**一字未改，零删除**；棘轮基线 marker 保持 rev46 快照"
    "（内容零变化，按父 marker 等价规则无需换快照）。\n\n"
)
anchor = f"## rev{OF} 变更说明"
idx = text.index(anchor)
text = text[:idx] + section + text[idx:]
ARCH.write_text(text, encoding="utf-8", newline="\n")
print(f"rev{REV} written; planned modules left:", sum(1 for x in block["modules"] if x["status"] == "planned"))

check = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "check", "arch/ARCH-0001.md"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("arch check exit", check.returncode, "|", (check.stdout or "").strip()[-160:])

block2, _ = arch_schema.parse(ARCH.read_text(encoding="utf-8"))
digest = arch_schema.content_digest(block2)
reason = block2["confirmation"]["reason"]
ph = review_placeholder.make_placeholder("arch", "ARCH-0001", REV, digest, reason=reason,
                                         target_milestone="M9", created_by="supervisor", at=AT)
(ROOT / f"reviews/ARCH-0001.rev{REV}.placeholder.json").write_text(
    json.dumps(ph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

debt_path = ROOT / "reviews/REVIEW-DEBT.json"
debt = json.loads(debt_path.read_text(encoding="utf-8-sig"))
debt["items"] = [it for it in debt["items"]
                 if not (it["artifact"]["id"] == "ARCH-0001" and it["artifact"]["rev"] == REV)]
debt["items"].append({
    "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": REV},
    "due": "2026-12-31", "owner": "supervisor",
    "reason": reason + f" 占位文件 reviews/ARCH-0001.rev{REV}.placeholder.json；独立复核并入 M9 收口前 astra 批次后销账。",
    "status": "placeholder", "target_milestone": "M9",
})
debt["updated_at"] = AT
debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items", len(debt["items"]))

reg = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "register", "arch/ARCH-0001.md", "--root", "."],
                     cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("register exit", reg.returncode, "|", (reg.stdout or "").strip()[-300:])
if reg.returncode != 0:
    print((reg.stderr or "")[-400:], file=sys.stderr)
    raise SystemExit("register failed")
subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "rebuild", "--root", "."],
               cwd=ROOT, capture_output=True, env=env, check=True)

DEFENSES = ROOT / "dispatch/M9/impact47-defenses.json"
DEFENSES.write_text(json.dumps({
    "contract_break": [{
        "kind": "task", "target": "DRW-0021/T06", "verdict": "no_break",
        "rationale": ("ARCH rev47 只做账实对齐：把已落盘的 supervisor_preview 由 planned 转 existing，"
                      "并把 PRD pin 从 rev40 换到 rev43。层、层间边、ADR、technology、target_state 零改动，"
                      "DRW-0021/T06 已交付的评审契约行为与用例不受影响。"),
        "evidence": "drawings/DRW-0021.md"}],
    "scope_drift": ("不适用：本版没有增删需求、组件、模块、层或层间边，也没有改目标态；"
                    "转正只是把「文件已落盘」这一事实写回 ARCH，PRD 侧改动已在 rev43 定稿并过 r3 评审。"),
    "silent_degrade": ("没有降级路径：零代码改动、零门禁强度变化；棘轮基线 marker 仍指 rev46 快照（内容零变化），"
                       "行数上限一个都没放宽。钉版可核：ARCH rev47 内容摘要与 PRD rev43 的 prd_hash 一起进注册事件。"),
}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

cmd = [sys.executable, "-X", "utf8", "-m", "codist.impact_cone", "record",
       "--prd-rev", str(PRD_REV), "--arch-rev", str(REV), "--level", "minor", "--milestones", "M9",
       "--summary", f"ARCH rev{REV}：{MODULE} 由 planned 转 existing + PRD pin 换到 rev{PRD_REV}（层/边/ADR/technology 零改动）",
       "--rationale", "arch check 报 E_ARCH_PRD_NOT_LATEST 与 E_ARCH_MODULE_UNMAPPED；合成一次账实对齐，不动架构面。",
       "--at", AT, "--decided-by", "supervisor", "--capability-ref", REF,
       "--defenses", "dispatch/M9/impact47-defenses.json", "--json"]
proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("impact exit", proc.returncode)
if proc.returncode != 0:
    print((proc.stdout or "")[-1200:])
    raise SystemExit("impact record failed")
record = json.loads(proc.stdout[proc.stdout.find("{"):proc.stdout.rfind("}") + 1])
print("impact:", impact_cone.write_record(str(ROOT), record).relative_to(ROOT).as_posix())
plan = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.plan", "--write"], cwd=ROOT,
                      capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("plan exit", plan.returncode)
final = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "check", "arch/ARCH-0001.md", "--json"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
print("final arch check exit", final.returncode)
print((final.stdout or "")[:600])
