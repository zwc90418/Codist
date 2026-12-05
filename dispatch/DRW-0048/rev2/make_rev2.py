"""生成 DRW-0048 rev2 候选稿：只扩 T01 写集 + REQ-184 最窄接缝。

用法（仓库根）：
    py -X utf8 dispatch/DRW-0048/rev2/make_rev2.py

不写账本、不注册；只产出 dispatch/DRW-0048/rev2/DRAW-0048.md。
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import drawing_schema, review_placeholder  # noqa: E402

SOURCE = ROOT / "drawings" / "DRW-0048.md"
OUT = ROOT / "dispatch" / "DRW-0048" / "rev2" / "DRAW-0048.md"
PLACEHOLDER = ROOT / "reviews" / "DRW-0048.rev2.placeholder.json"
AT = datetime.now().astimezone().isoformat(timespec="seconds")
CAP = "operator@2026-11-30:m10a-c02-seam#DRW48-rev2"

text = SOURCE.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
if not match:
    raise SystemExit("machine block not found")
block = json.loads(match.group(1))

block["revision"] = 2

modules = block["architecture"]["modules"]
if any(item.get("id") == "arch_ratchet" for item in modules):
    raise SystemExit("arch_ratchet already present")
modules.append({
    "id": "arch_ratchet",
    "layer": "service",
    "path_prefix": "src/codist/arch_ratchet.py",
    "responsibility": "棘轮基线与授权/额度校验",
    "change_reason": "T01：REQ-184 最窄接缝——未结算分配绑定授权 seq，头寸门复核授权有效/撤销/到期；_active_grant 识别十进制 grant_id",
})

if not any(item.get("module") == "arch_ratchet" for item in block.get("handover", [])):
    block.setdefault("handover", []).append({
        "module": "arch_ratchet",
        "to_drawing": "DRW-0048",
        "to_task": "T01",
        "capability_ref": CAP,
    })

wiring = block["architecture"]["wiring"]
if not any(item.get("id") == "W-10" for item in wiring):
    wiring.append({
        "id": "W-10",
        "from": "entrypoint:EP-01",
        "to": "arch_ratchet#allocation_valid",
        "negative_case": "撤销或过期后 allocation_valid 仍放行时，C-02 必须仍红。",
        "e2e": {
            "cmd": "{python} -m unittest tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid",
            "expect_exit": 0,
        },
        "negative": {
            "cmd": "{python} -m unittest tests.test_m10_grant.Grant.test_allocation_invalid_after_revoke",
            "expect_exit": 0,
            "error_code": "E_FIELD_OUT_OF_RANGE",
        },
    })

t01 = next(item for item in block["tasks"] if item["task_id"] == "T01")
decl = t01["declarations"]
if not any(item.get("path") == "src/codist/arch_ratchet.py" for item in decl["modified"]):
    decl["modified"].append({
        "path": "src/codist/arch_ratchet.py",
        "reason": "T01：只加 allocation_valid 只读接缝与十进制 grant_id 撤销识别；不改历史基线",
    })
if "arch_ratchet#allocation_valid" not in decl["authority_of"]:
    decl["authority_of"].append("arch_ratchet#allocation_valid")
if not any(item.get("id") == "D-04" for item in t01["deliverables"]):
    t01["deliverables"].append({
        "id": "D-04",
        "kind": "artifact",
        "name": "src/codist/arch_ratchet.py",
        "shape": "REQ-184 最窄接缝：新增 `allocation_valid(events, allocation, now)`，按 `allocation.grant_seq` 复核绑定授权未过期、未撤销且为 `ratchet_headroom@1`；`_active_grant` 同时识别十进制 `grant_id`。不新增 `ratchet.allocated` 事件，不改历史基线。",
        "infrastructure": {
            "owner": "arch_ratchet",
            "reason": "T01 为本图该模块唯一属主，只加只读接缝与十进制撤销识别",
        },
        "req_refs": ["REQ-201"],
    })

c02 = next(step for step in t01["steps"] if step["run"]["id"] == "C-02")
c02["do"] = (
    "分别构造到期与合法撤销；注入时钟检查 now>=expires_at；list 标记并按 kind、时效和目标筛选。"
    "构造一笔绑定授权 seq 的未结算分配，先经 `arch_ratchet.allocation_valid(events, allocation, now)` 为绿，"
    "再撤销该授权并证同一分配变红；不能只比 list 文案。"
)

block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": CAP,
    "drawing_hash": "0" * 64,
}
block["confirmation"]["drawing_hash"] = drawing_schema.drawing_hash(block)
digest = block["confirmation"]["drawing_hash"]

placeholder = review_placeholder.make_placeholder(
    "drawing", "DRW-0048", 2, digest,
    reason="DRW-0048 rev2：T01 补 REQ-184 最窄接缝（C-02 依赖）",
    target_milestone="M10A",
    created_by="supervisor",
    at=AT,
)
PLACEHOLDER.parent.mkdir(parents=True, exist_ok=True)
PLACEHOLDER.write_text(json.dumps(placeholder, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

OUT.parent.mkdir(parents=True, exist_ok=True)
body = json.dumps(block, ensure_ascii=False, indent=2)
OUT.write_text(text[:match.start()] + "```codist-drawing\n" + body + "\n```" + text[match.end():], encoding="utf-8")
print(json.dumps({"candidate": str(OUT), "revision": block["revision"],
                  "drawing_hash": digest, "placeholder": str(PLACEHOLDER),
                  "capability_ref": CAP, "at": AT}, ensure_ascii=False, indent=2))
