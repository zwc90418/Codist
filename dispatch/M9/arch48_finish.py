"""ARCH rev48 收尾：棘轮新快照 + marker + 授权 grant + 变更说明节。"""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from codist import arch_ratchet, ledger_store

ROOT = Path(".")
ARCH = ROOT / "arch" / "ARCH-0001.md"
RATCHET = ROOT / "arch" / "ratchet.json"
REV = 48
CAPABILITY = "operator@2026-11-29:unattended-closeout#ARCH48"
AT = datetime.now().astimezone().isoformat(timespec="seconds")

raw = RATCHET.read_bytes()
digest = hashlib.sha256(raw).hexdigest()
snapshot = ROOT / "arch" / "ratchet-baselines" / f"ARCH-0001.rev{REV}.json"
snapshot.write_bytes(raw)
print("snapshot", snapshot.name, digest[:12])

parent_sha = "36e62fb4c9e58d0535b761cd220ad2bf49371aae181499f45323308b562dc1d0"
parent = json.loads((ROOT / "arch" / "ratchet-baselines" / "ARCH-0001.rev46.json").read_text(encoding="utf-8-sig"))
child = json.loads(raw.decode("utf-8-sig"))
changes = arch_ratchet._changes(parent, child)
print("changes", json.dumps(changes, ensure_ascii=False))

marker = {"path": f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json", "sha256": digest}
reason = arch_ratchet._reason(marker, parent_sha, changes)

text = ARCH.read_text(encoding="utf-8")
pattern = re.compile(r"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001\.rev\d+\.json sha256=[0-9a-f]{64} -->")
text, count = pattern.subn(
    f"<!-- codist-ratchet-baseline@1 path={marker['path']} sha256={digest} -->", text)
if count != 1:
    raise SystemExit(f"marker replaced {count} times")

match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
if block["revision"] not in (47, 48):
    raise SystemExit(f"expected 47/48, got {block['revision']}")
block["title"] = "M9 收口：7 个 supervisor_* 模块转正、worker-runtime 认领 REQ-182、PRD pin 到 rev47"
block["revision"] = REV
block["confirmation"]["at"] = AT
block["confirmation"]["capability_ref"] = CAPABILITY
text = text[: match.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[match.end(1):]

section = f"""## rev{REV} 变更说明（M9 收口：模块转正 + REQ-182 认领 + PRD pin 跟版）

> 触发：M9 收口要（a）把 DRW-0042/0043/0044 已交付的 7 个 `supervisor_*` 模块由 `planned` 转 `existing`；
> （b）让 `(PRD rev47, ARCH rev48)` 的冲击锥可判——REQ-182 若无人认领，`impact@2` 只能给出
> `degraded_unknown`，任何钉 rev47 的图纸都会被 `E_IMPACT_HOLD` 冻结。
>
> 变更范围（**只动五处**）：① 模块 `supervisor_brief` / `supervisor_lease` / `supervisor_handover` /
> `supervisor_adhoc` / `supervisor_judge` / `supervisor_authority` / `supervisor_converge` 的 `status`
> 由 `planned` 改为 `existing`；② 组件 `worker-runtime` 的 `req_refs` 追加 `REQ-182`；
> ③ `prd` pin 由 rev43 换到 **rev47**（`71a06c7e…`）；④ 棘轮补 7 条新增模块基线与新快照
> `arch/ratchet-baselines/ARCH-0001.rev{REV}.json`，marker 指向它；⑤ `confirmation` 按真实墙钟代签并追加本节。
>
> **不动**：`layers`、层间边、`adrs`、`technology`、`build_buy`、`current_state`、`target_state`、`gaps`、
> `migrations` 一字未改；没有新增模块、没有删除模块、没有放宽任何行数上限（7 条新条目取当前实测行数）。
"""

anchor = "# ARCH-0001\n\n"
if not text.startswith(anchor):
    raise SystemExit("unexpected ARCH head")
text = anchor + section + "\n" + text[len(anchor):]
ARCH.write_text(text, encoding="utf-8", newline="\n")

event = ledger_store.Ledger(ROOT).append(
    "grant.recorded",
    {"id": "codist.supervisor", "role": "supervisor"},
    {"id": "ARCH-0001", "kind": "arch", "rev": REV},
    {
        "authorization": CAPABILITY,
        "expires_at": "2027-03-31T23:59:59+08:00",
        "object": {"id": "ARCH-0001", "kind": "arch", "revision": REV},
        "reason": reason,
    },
    at=AT,
)
print("grant seq", event["seq"], "rev", REV, "at", AT)
