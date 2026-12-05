"""ARCH rev48 修正：≤LINE_LIMIT 的模块不需要棘轮条目，撤掉 7 条与那份 grant。"""

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from codist import ledger_store

ROOT = Path(".")
ARCH = ROOT / "arch" / "ARCH-0001.md"
RATCHET = ROOT / "arch" / "ratchet.json"
REV = 48
PROMOTE = ["supervisor_brief", "supervisor_lease", "supervisor_handover", "supervisor_adhoc",
           "supervisor_judge", "supervisor_authority", "supervisor_converge"]

ratchet = json.loads(RATCHET.read_text(encoding="utf-8"))
removed = {}
for name in PROMOTE:
    key = f"src/codist/{name}.py"
    if key in ratchet:
        removed[key] = ratchet.pop(key)
RATCHET.write_text(json.dumps(ratchet, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                   encoding="utf-8", newline="\n")
raw = RATCHET.read_bytes()
digest = hashlib.sha256(raw).hexdigest()
snapshot = ROOT / "arch" / "ratchet-baselines" / f"ARCH-0001.rev{REV}.json"
snapshot.write_bytes(raw)
print("removed", removed, "entries", len(ratchet), "sha", digest[:12])

text = ARCH.read_text(encoding="utf-8")
pattern = re.compile(r"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001\.rev\d+\.json sha256=[0-9a-f]{64} -->")
text, count = pattern.subn(
    f"<!-- codist-ratchet-baseline@1 path=arch/ratchet-baselines/ARCH-0001.rev{REV}.json sha256={digest} -->", text)
if count != 1:
    raise SystemExit(f"marker replaced {count}")

text = text.replace(
    "> ④ 棘轮补 7 条新增模块基线与新快照\n> `arch/ratchet-baselines/ARCH-0001.rev{REV}.json`，marker 指向它；".replace("{REV}", str(REV)),
    "> ④ 棘轮：7 个模块都在 `LINE_LIMIT` 以内（380–400 行），按现行口径**不需要**例外条目，"
    "只把基线快照刷到\n> `arch/ratchet-baselines/ARCH-0001.rev" + str(REV) + ".json`，marker 指向它；",
)
text = text.replace(
    "没有放宽任何行数上限（7 条新条目取当前实测行数）。",
    "没有新增或放宽任何行数上限（7 个模块均未超 `LINE_LIMIT`，故无例外条目）。",
)
ARCH.write_text(text, encoding="utf-8", newline="\n")

at = datetime.now().astimezone().isoformat(timespec="seconds")
event = ledger_store.Ledger(ROOT).append(
    "grant.revoked",
    {"id": "codist.supervisor", "role": "supervisor"},
    {"id": "ARCH-0001", "kind": "arch", "rev": REV},
    {
        "capability_ref": "grant.recorded#1135",
        "reason": "核错：7 个模块均在 LINE_LIMIT 以内，不需要棘轮例外条目；该授权未被使用，撤销留痕。",
    },
    at=at,
)
print("revoked at seq", event["seq"])
