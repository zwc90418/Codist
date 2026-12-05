"""ARCH rev46：只把 ownership.py 的棘轮例外降级为存量基线（操作员决议 A）。

做四件事，一步不留：
1. 新快照 arch/ratchet-baselines/ARCH-0001.rev46.json = 当前 arch/ratchet.json 逐字节；
2. 把 ARCH md 的 codist-ratchet-baseline marker 指到 rev46 与新 sha256；
3. 机器块 revision 45 → 46、title 跟版、confirmation 换成真实墙钟与 operation 授权；
4. 在 H1 之后插入 rev46 变更说明。
"""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(r"F:\codist")
RATCHET = ROOT / "arch" / "ratchet.json"
ARCH = ROOT / "arch" / "ARCH-0001.md"
REV = 46
AT = datetime.now().astimezone().isoformat(timespec="seconds")

raw = RATCHET.read_bytes()
digest = hashlib.sha256(raw).hexdigest()
snapshot = ROOT / "arch" / "ratchet-baselines" / f"ARCH-0001.rev{REV}.json"
snapshot.write_bytes(raw)
print("snapshot", snapshot.name, len(raw), digest[:16])

text = ARCH.read_text(encoding="utf-8")
marker = re.compile(r"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001\.rev\d+\.json sha256=[0-9a-f]{64} -->")
new_marker = f"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001.rev{REV}.json sha256={digest} -->"
text, n = marker.subn(new_marker, text)
if n != 1:
    raise SystemExit(f"marker replaced {n} times")

m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(m.group(1))
if block["revision"] + 1 != REV:
    raise SystemExit(f"expected 45 -> {REV}, got {block['revision']}")
block["revision"] = REV
block["title"] = "M9 收口：ownership.py 棘轮例外降级为存量基线"
block["confirmation"] = {
    "by": "supervisor",
    "at": AT,
    "capability_ref": "operator@2026-11-26:unattended-M9#ARCH46-ratchet-A",
    "reason": (
        "操作员 2026-11-26 决议选 A：把 src/codist/ownership.py 的棘轮例外（原 due=M9@2027-03-31，上限 1206）"
        "降级为与其余 45 个文件一致的存量基线——上限收紧到实测 1154，保留 owner=supervisor，去掉里程碑到期锚。"
        "只改 arch/ratchet.json 一个条目与本节；模块、层、层间边、ADR、technology、PRD pin（仍 rev40）一字未改。"
    ),
}
text = text[: m.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[m.end(1):]

section = f"""## rev{REV} 变更说明（M9 收口：ownership.py 棘轮例外降级为存量基线）

> 触发：`codist.closure check --milestone M9` 报 `E_ARCH_RATCHET arch/ratchet.json#src/codist/ownership.py`——
> 该条目挂着 `due: "M9@2027-03-31"`，而 M9 是计划里最后一个里程碑，例外在收口时必然自爆。
> 操作员在 2026-11-26 明确选 A（降级为存量基线），不走 B（真拆 1154 行的 `ownership.py`）。

> 变更范围：**只动四处** —— ① `revision` **45 → 46**、`title` 跟版；② `arch/ratchet.json` 的
> `src/codist/ownership.py` 条目由 `{{due: M9@2027-03-31, lines: 1206}}` 收紧为 `{{lines: 1154}}`（去到期锚、保留 owner）；
> ③ ratchet 基线 marker 指向新快照 `arch/ratchet-baselines/ARCH-{REV:04d}.rev{REV}.json`；
> ④ `confirmation` 按真实墙钟 `{AT}` 由 `supervisor` 凭 `operator@2026-11-26:unattended-M9#ARCH46-ratchet-A` 代签，并追加本节。

> **不动的部分**：`prd` pin 仍 **rev40**；`components`、`layers`、层间边、`adrs`、`technology`、
> `build_buy`、`current_state`、`gaps`、`migrations`、`target_state` 与全部模块 **一字未改，零删除**。
> 不是放宽：上限从 1206 **收紧到 1154**，实际行数不变。

"""
anchor = "# ARCH-0001\n\n"
if not text.startswith(anchor):
    raise SystemExit("unexpected ARCH head")
text = anchor + section + text[len(anchor):]
ARCH.write_text(text, encoding="utf-8", newline="\n")
print("revision", REV, "title", block["title"], "marker sha", digest[:12])
