"""ARCH rev36: promote supervisor_loop to existing (status-only revision + placeholder + debt)."""

import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from codist import arch_schema

AT = datetime.now().astimezone().isoformat(timespec="seconds")
DOC = Path("arch/ARCH-0001.md")
text = DOC.read_text(encoding="utf-8").replace("\r\n", "\n")

if '"revision": 36,' in text:
    raise SystemExit("already rev36")

note = f"""# ARCH-0001

## rev36 变更说明（M9a：`supervisor_loop` 转正为 existing）

> 触发：T02「`supervisor_loop` 单实例守护锁 + 2s tick + 心跳节流 + `ops.jsonl` 轮转 + `logs` 子命令」
> 已把 `src/codist/supervisor_loop.py`（397 行）与 `tests/test_supervisor_loop.py`（563 行）落盘，
> `arch check` 因此报 `W_ARCH_PLANNED_MATERIALIZED`（已落盘但 ARCH 仍标 `planned`）。按「施工期告警、
> 转正前禁止 register 与收口」的口径，本版把它转正。

> 变更范围：**只动四处** —— ① `revision` **35 → 36**、`title` 跟版；
> ② 模块 `supervisor_loop`（`layer=service`）`status` `planned → existing`；
> ③ `confirmation` 按真实墙钟 `{AT}` 由 `supervisor` 凭 `operator@2026-11-25:unattended-M9#ARCH36` 代签；
> ④ 追加本节变更说明。

> **不动的部分**：`prd` pin 仍 **rev40**；`components`、`layers`、层间边、`adrs`、`technology`、
> `build_buy`、`current_state`、`gaps`、`migrations`、`target_state` 与其余 **149 个模块**
> （含剩余 9 个 `planned` 的 supervisor 子模块）**一字未改，零删除** —— 不命中四条 ARCH 禁区。

> 影响面：与 rev35 的差异只有上述四处；`(PRD rev40, ARCH rev36)` 的影响面记录按 PRD 候选集加宽
> （只能加宽，不能低于候选集）。

## rev35 变更说明"""

text = text.replace("# ARCH-0001\n\n## rev35 变更说明", note, 1)
text = text.replace('"revision": 35,\n  "title": "M9a 施工：supervisor 骨架与 supervisor_config 转正（rev35）",',
                    '"revision": 36,\n  "title": "M9a 施工：supervisor_loop 转正（rev36）",', 1)
old_module = ('      "id": "supervisor_loop",\n      "component": "supervisor",\n      "layer": "service",\n'
              '      "status": "planned"')
new_module = old_module.replace('"planned"', '"existing"')
if old_module not in text:
    raise SystemExit("supervisor_loop planned block not found")
text = text.replace(old_module, new_module, 1)
old_conf = '''    "at": "2026-11-25T11:10:45+08:00",
    "capability_ref": "operator@2026-11-25:unattended-M9#ARCH35",
    "reason": "M9a：supervisor 与 supervisor_config 两个模块已落盘'''
new_conf = f'''    "at": "{AT}",
    "capability_ref": "operator@2026-11-25:unattended-M9#ARCH36",
    "reason": "M9a：supervisor_loop（单实例排他锁 + 2s tick + 心跳节流 + ops.jsonl 轮转 + logs）已落盘'''
if old_conf not in text:
    raise SystemExit("confirmation block not found")
text = text.replace(old_conf, new_conf, 1)
DOC.write_text(text, encoding="utf-8", newline="\n")

block, findings = arch_schema.parse(text)
if block is None or findings:
    raise SystemExit(f"parse failed: {findings}")
digest = arch_schema.content_digest(block)
print("revision", block["revision"], "planned", sum(1 for m in block["modules"] if m.get("status") == "planned"))
print("digest", digest)

check = subprocess.run([sys.executable, "-X", "utf8", "-m", "codist.arch", "check", "arch/ARCH-0001.md"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
print("check exit", check.returncode, check.stdout.strip()[-300:])

placeholder = {
    "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": 36},
    "at": AT,
    "created_by": "supervisor",
    "prompt": "此处待开发：ARCH ARCH-0001 rev36 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/ARCH-0001.rev36.review.json，或在后续里程碑由机器化评审替代。",
    "reason": "rev36 只把已落盘的 supervisor_loop（src/codist/supervisor_loop.py 397 行、tests/test_supervisor_loop.py）由 planned 转 existing；PRD pin 仍 rev40，其余 149 个模块与层/边/ADR/technology 一字未改、零删除。独立复核并入 M9 收口前一次性 astra 批次。",
    "schema": "codist/placeholder@1",
    "target_milestone": "M9",
}
Path("reviews/ARCH-0001.rev36.placeholder.json").write_text(
    json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

debt_path = Path("reviews/REVIEW-DEBT.json")
debt = json.loads(debt_path.read_text(encoding="utf-8"))
if any(it["artifact"]["id"] == "ARCH-0001" and it["artifact"]["rev"] == 36 for it in debt["items"]):
    raise SystemExit("debt row already present")
debt["items"].append({
    "artifact": {"hash": digest, "id": "ARCH-0001", "kind": "arch", "rev": 36},
    "due": "2026-12-31",
    "owner": "supervisor",
    "reason": "ARCH rev36：supervisor_loop 由 planned 转 existing（T02 已落盘 supervisor_loop.py 与 test_supervisor_loop.py）。占位文件 reviews/ARCH-0001.rev36.placeholder.json；独立复核并入 M9 收口前一次性 astra 批次后销账。",
    "status": "placeholder",
    "target_milestone": "M9",
})
debt["updated_at"] = AT
debt_path.write_text(json.dumps(debt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("debt items", len(debt["items"]))
