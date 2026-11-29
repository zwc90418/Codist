"""Follow the rev49 ratchet pattern for PRD rev51 and claim REQ-202 in review."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from codist import arch_ratchet, arch_schema, prd
from codist.canonical import prd_hash

ROOT = Path(__file__).resolve().parents[2]
ARCH_MD = ROOT / "arch/ARCH-0001.md"
REV = 52
CAPABILITY = "operator@2026-11-29T23:31+08:00:prd51-follow-pin#ARCH52"
PARENT = "arch/ratchet-baselines/ARCH-0001.rev51.json"
SNAPSHOT = f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json"


def main() -> None:
    prd_block, findings = prd.read_document(ROOT / "prd/PRD-0001.md")
    if findings or prd_block is None or prd_block["revision"] != 51:
        raise SystemExit(f"PRD rev51 读不出：{findings[:2]}")
    text = ARCH_MD.read_text(encoding="utf-8")
    match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    if match is None:
        raise SystemExit("找不到 codist-arch 围栏")
    block = json.loads(match.group(1))
    if block["revision"] != REV - 1 or block["prd"]["rev"] != 50:
        raise SystemExit("预期 ARCH rev51 钉 PRD rev50")

    parent = (ROOT / PARENT).read_bytes()
    current = (ROOT / "arch/ratchet.json").read_bytes()
    parent_sha = hashlib.sha256(parent).hexdigest()
    changes = arch_ratchet._changes(json.loads(parent), json.loads(current))
    if changes or current != parent:
        raise SystemExit("跟 pin 不允许改棘轮内容")
    marker = {"path": SNAPSHOT, "sha256": hashlib.sha256(current).hexdigest()}
    old_marker = f"<!-- codist-ratchet-baseline@1 path={PARENT} sha256={parent_sha} -->"
    new_marker = f"<!-- codist-ratchet-baseline@1 path={SNAPSHOT} sha256={marker['sha256']} -->"
    if text.count(old_marker) != 1 or (ROOT / SNAPSHOT).exists():
        raise SystemExit("父 marker 不唯一或新快照已存在")

    review = next(row for row in block["components"] if row["id"] == "review")
    m10 = next(row for row in block["target_state"] if row["id"] == "M10")
    if "REQ-202" in review["req_refs"] or "REQ-202" in m10["req_refs"]:
        raise SystemExit("REQ-202 已认领")
    review["req_refs"].append("REQ-202")
    m10["req_refs"].append("REQ-202")
    m10["statement"] += " M10B 另交付跨派发取前报，由既有 review 组件承接。"
    block["revision"] = REV
    block["prd"] = {"id": prd_block["prd_id"], "rev": 51, "hash": prd_hash(prd_block)}
    block["confirmation"] = {
        "by": "supervisor",
        "at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="microseconds"),
        "capability_ref": CAPABILITY,
        "reason": "M10 合同跟版：钉 PRD rev51，review 认领 M10B 的 REQ-202；模块、依赖和棘轮不变。",
    }
    text = (text[:match.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[match.end(1):]).replace(old_marker, new_marker, 1)
    anchor = "# ARCH-0001\n\n"
    if not text.startswith(anchor):
        raise SystemExit("ARCH 文件头不是预期形状")
    section = (
        "## rev52 变更说明（跟 PRD rev51 pin；review 认领 REQ-202）\n\n"
        "> 跟 PRD rev51 pin，既有 review 组件和 M10 target_state 认领 M10B 的跨派发取前报；不增模块或依赖。"
        "父快照为 rev51，棘轮内容逐字相同，变更集为空。\n\n"
    )
    (ROOT / SNAPSHOT).write_bytes(current)
    ARCH_MD.write_text(anchor + section + text[len(anchor):], encoding="utf-8", newline="\n")
    print(f"ARCH rev{REV} hash={arch_schema.content_digest(block)}")
    print(arch_ratchet._reason(marker, parent_sha, changes))


if __name__ == "__main__":
    main()
