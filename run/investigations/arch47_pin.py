"""ARCH rev47: pure PRD pin refresh (PRD rev40 -> rev43). No module/layer/edge/ADR/technology change.

arch check blocked the whole tree with E_ARCH_PRD_NOT_LATEST: ARCH.prd must point at the latest
registered PRD. The ratchet marker stays on rev46, which arch_ratchet accepts when the marker is
unchanged from the parent revision.
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import arch_schema  # noqa: E402

ROOT = Path(r"F:\codist")
ARCH = ROOT / "arch/ARCH-0001.md"
REV, OF = 47, 46
NOW = datetime.now(tz=timezone(timedelta(hours=8))).replace(microsecond=0)
AT = NOW.isoformat()
PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
REF = "operator@2026-11-27:unattended-M9#REQ142-delta"

text = ARCH.read_text(encoding="utf-8")
match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]
block["revision"] = REV
block["prd"] = {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH}
block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": REF,
    "reason": (
        "纯钉版：只把 ARCH 钉住的 PRD 从 rev40 换到 rev43（REQ-142 的 delta 前报口径与 AC-167/c11）。"
        "模块、层、层间边、ADR、technology、build_buy 与 ratchet 基线一字未改，"
        "ARCH 正文其余内容逐字不变；授权来自操作员 2026-11-27 对 rev41/42/43 这一系列修订的裁定 A。"
    ),
}
note = (
    "## rev47 变更说明（PRD 纯钉版）\n\n"
    "> 触发：`codist.arch check` 报 `E_ARCH_PRD_NOT_LATEST`——PRD 已登记到 rev43，而 ARCH 仍钉 rev40。\n"
    "> 变更范围：**只有四处** —— ① `revision` 46 → 47；② 机器块 `prd` 换到 rev43 的 `{id,rev,hash}`；\n"
    "> ③ `confirmation` 按真实墙钟与授权重签；④ 本说明。棘轮基线 marker 保持 rev46（内容零变化，\n"
    "> 按 `arch_ratchet` 的父 marker 等价规则无需换快照），模块/层/边/ADR/technology 零改动。\n\n"
)
lines = text.split("\n")
# 插入到第一个 "## " 标题之前（rev46 说明之前），标题保持文件原有的 # ARCH-0001 在最前
first_section = next(i for i, line in enumerate(lines) if line.startswith("## "))
new_text = "\n".join(lines[:first_section]) + "\n" + note + "\n".join(lines[first_section:])
new_text = new_text.replace(match.group(1), json.dumps(block, ensure_ascii=False, indent=2), 1)
ARCH.write_text(new_text, encoding="utf-8")
print("ARCH md rewritten:", ARCH.stat().st_size, "B")
parsed, findings = arch_schema.parse(ARCH.read_text(encoding="utf-8"))
print("parse ok:", parsed is not None, "findings:", findings)
print("digest:", arch_schema.content_digest(parsed)[:16])
print("prd pin:", json.dumps(parsed["prd"], ensure_ascii=False))
