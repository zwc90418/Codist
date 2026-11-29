"""ARCH rev48：7 个 planned 模块转 existing + worker-runtime 认领 REQ-182 + 棘轮补条目；pin 到 PRD rev47。"""

import json
import re
from datetime import datetime
from pathlib import Path

from codist import arch_schema

PATH = Path("arch/ARCH-0001.md")
FENCE = "```codist-arch\n"
PRD_REV, PRD_HASH = 47, "71a06c7ec40ebb6caaf55e0275a4fb045fd86f8bb7c95502084fe720d1739ae9"
PROMOTE = [
    "supervisor_brief", "supervisor_lease", "supervisor_handover",
    "supervisor_adhoc", "supervisor_judge", "supervisor_authority", "supervisor_converge",
]
CAPABILITY = "operator@2026-11-29:unattended-closeout#ARCH48"

text = PATH.read_text(encoding="utf-8")
start = text.index(FENCE) + len(FENCE)
end = text.index("\n```", start)
block = json.loads(text[start:end])
assert block["revision"] == 47, block["revision"]

promoted = []
for module in block["modules"]:
    if module.get("id") in PROMOTE:
        assert module.get("status") == "planned", module
        module["status"] = "existing"
        promoted.append(module["id"])
assert sorted(promoted) == sorted(PROMOTE), promoted

component = next(item for item in block["components"] if item.get("id") == "worker-runtime")
refs = set(component.get("req_refs") or [])
assert "REQ-151" in refs
refs.add("REQ-182")
component["req_refs"] = sorted(refs, key=lambda value: int(value.split("-")[1]))

block["prd"] = {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH}
block["confirmation"] = {
    "by": "supervisor",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "capability_ref": CAPABILITY,
    "reason": (
        "M9 收口（操作员 2026-11-29 无人值守授权）：① DRW-0042/0043/0044 交付的 7 个 supervisor_* 模块由 "
        "planned 转 existing；② worker-runtime 组件认领 REQ-182（评审执行位置：worker 触发、宿主执行），"
        "使 (PRD rev47, ARCH rev48) 的冲击锥对新需求可判；③ ARCH 钉住的 PRD 由 rev43 换到 rev47。"
        "层、层间边、ADR、technology、build_buy、target_state 零改动。"
    ),
}
assert arch_schema is not None
block["revision"] = 48

ratchet_path = Path("arch/ratchet.json")
ratchet = json.loads(ratchet_path.read_text(encoding="utf-8"))
added = {}
for name in PROMOTE:
    key = f"src/codist/{name}.py"
    if key in ratchet:
        continue
    lines = len(Path(key).read_text(encoding="utf-8").splitlines())
    ratchet[key] = {"lines": lines, "owner": "supervisor"}
    added[key] = lines
ratchet_path.write_text(json.dumps(ratchet, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                        encoding="utf-8", newline="\n")

tmp = PATH.with_suffix(".md.tmp")
tmp.write_text(text[:start] + json.dumps(block, ensure_ascii=False, indent=2) + text[end:],
               encoding="utf-8", newline="\n")
tmp.replace(PATH)
print("promoted", promoted)
print("ratchet added", added, "total", len(ratchet))
