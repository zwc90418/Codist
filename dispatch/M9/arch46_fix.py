"""修正 rev46：ownership.py 实际上限就是 1206（先前 1154 是 PowerShell 默认编码的误读）。

本脚本一次性做对：
1. arch/ratchet.json 的 ownership 条目改成 {lines: 1206, owner: supervisor}（只去到期锚，不动上限）；
2. 重写 rev46 快照 = 新字节；
3. ARCH md 的 marker sha256 跟着换（revision 已是 46）；
4. 改正文里「收紧到 1154」的错述；
5. 落一条 reason 与之匹配的 grant.recorded。
"""

import hashlib
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import arch_ratchet, ledger_store  # noqa: E402

ROOT = Path(r"F:\codist")
REV = 46
AT = datetime.now().astimezone().isoformat(timespec="seconds")
RATCHET = ROOT / "arch" / "ratchet.json"
ARCH = ROOT / "arch" / "ARCH-0001.md"
SNAP = ROOT / "arch" / "ratchet-baselines" / f"ARCH-0001.rev{REV}.json"

data = json.loads(RATCHET.read_text(encoding="utf-8-sig"))
entry = data["src/codist/ownership.py"]
entry.pop("due", None)
entry["lines"] = 1206
RATCHET.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
raw = RATCHET.read_bytes()
SNAP.write_bytes(raw)
digest = hashlib.sha256(raw).hexdigest()
print("ratchet entry", json.dumps(entry, ensure_ascii=False), "sha", digest[:16])

text = ARCH.read_text(encoding="utf-8")
marker = re.compile(r"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001\.rev\d+\.json sha256=[0-9a-f]{64} -->")
text, n = marker.subn(
    f"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001.rev{REV}.json sha256={digest} -->", text)
if n != 1:
    raise SystemExit(f"marker replaced {n} times")
text = text.replace(
    "`src/codist/ownership.py` 条目由 `{due: M9@2027-03-31, lines: 1206}}` 收紧为 `{lines: 1154}}`（去到期锚、保留 owner）",
    "`src/codist/ownership.py` 条目去掉 `due: \"M9@2027-03-31\"` 到期锚（`lines: 1206` 与 `owner` 原样保留）",
)
text = text.replace("上限从 1206 **收紧到 1154**，实际行数不变。", "上限与实际行数都没动（1206），只把里程碑到期锚换成普通存量基线。")
text = text.replace(
    "② `arch/ratchet.json` 的\n> `src/codist/ownership.py` 条目由 `{due: M9@2027-03-31, lines: 1206}}` 收紧为 `{lines: 1154}}`（去到期锚、保留 owner）；",
    "② `arch/ratchet.json` 的\n> `src/codist/ownership.py` 条目去掉 `due: \"M9@2027-03-31\"` 到期锚（`lines: 1206` 与 `owner` 原样保留）；",
)
ARCH.write_text(text, encoding="utf-8", newline="\n")

parent_raw = (ROOT / "arch" / "ratchet-baselines" / "ARCH-0001.rev31.json").read_bytes()
parent = json.loads(parent_raw.decode("utf-8-sig"))
child = json.loads(raw.decode("utf-8-sig"))
changes = arch_ratchet._changes(parent, child)
reason = arch_ratchet._reason({"path": f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json", "sha256": digest},
                              hashlib.sha256(parent_raw).hexdigest(), changes)
print("changes", json.dumps(changes, ensure_ascii=False))
event = ledger_store.Ledger(ROOT).append(
    "grant.recorded",
    {"id": "codist.supervisor", "role": "supervisor"},
    {"id": "ARCH-0001", "kind": "arch", "rev": REV},
    {
        "authorization": "operator@2026-11-26:unattended-M9#ARCH46-ratchet-A",
        "expires_at": "2027-03-31T23:59:59+08:00",
        "object": {"id": "ARCH-0001", "kind": "arch", "revision": REV},
        "reason": reason,
    },
    at=AT,
)
print("grant seq", event["seq"])
