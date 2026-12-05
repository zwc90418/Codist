"""Follow arch_rev50.py with a pin-only update and a byte-identical ratchet snapshot."""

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
REV = 51
CAPABILITY = "operator@2026-11-29:m10-rev50#ARCH51"
PARENT = "arch/ratchet-baselines/ARCH-0001.rev50.json"
SNAPSHOT = f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json"


def main() -> None:
    prd_block, findings = prd.read_document(ROOT / "prd/PRD-0001.md")
    if findings or prd_block is None or prd_block["revision"] != 50:
        raise SystemExit(f"PRD rev50 读不出：{findings[:2]}")
    text = ARCH_MD.read_text(encoding="utf-8")
    match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    if match is None:
        raise SystemExit("找不到 codist-arch 围栏")
    block = json.loads(match.group(1))
    if block["revision"] != REV - 1 or block["prd"]["rev"] != 49:
        raise SystemExit("预期 ARCH rev50 钉 PRD rev49")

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

    block["revision"] = REV
    block["prd"] = {"id": prd_block["prd_id"], "rev": 50, "hash": prd_hash(prd_block)}
    block["confirmation"] = {
        "by": "supervisor",
        "at": datetime.now(ZoneInfo("Asia/Shanghai")).isoformat(timespec="microseconds"),
        "capability_ref": CAPABILITY,
        "reason": "M10 首图前置：仅跟 PRD rev50 pin，模块、依赖与棘轮内容不变。",
    }
    text = (text[:match.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[match.end(1):]).replace(old_marker, new_marker, 1)
    anchor = "# ARCH-0001\n\n"
    if not text.startswith(anchor):
        raise SystemExit("ARCH 文件头不是预期形状")
    section = (
        "## rev51 变更说明（M10 首图前置：仅跟 PRD rev50 pin）\n\n"
        "> 保留 rev50 的架构语义，更新 PRD pin、版本确认及棘轮快照 marker。"
        "父快照为 rev50，棘轮内容逐字相同，变更集为空。\n\n"
    )
    (ROOT / SNAPSHOT).write_bytes(current)
    ARCH_MD.write_text(anchor + section + text[len(anchor):], encoding="utf-8", newline="\n")
    print(f"ARCH rev{REV} hash={arch_schema.content_digest(block)}")
    print(arch_ratchet._reason(marker, parent_sha, changes))


if __name__ == "__main__":
    main()
