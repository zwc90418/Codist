"""rev46 的棘轮基线变更授权：按 arch_ratchet 自己的 canonical 口径生成 reason，再落 grant.recorded。"""

import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, r"F:\codist\src")
from codist import arch_ratchet, ledger_store  # noqa: E402

ROOT = Path(r"F:\codist")
REV = 46
AT = datetime.now().astimezone().isoformat(timespec="seconds")
parent_path = ROOT / "arch" / "ratchet-baselines" / "ARCH-0001.rev31.json"
child_path = ROOT / "arch" / "ratchet.json"

parent_sha = hashlib.sha256(parent_path.read_bytes()).hexdigest()
child_sha = hashlib.sha256(child_path.read_bytes()).hexdigest()
marker = {"path": f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json", "sha256": child_sha}
parent = json.loads(parent_path.read_text(encoding="utf-8-sig"))
child = json.loads(child_path.read_text(encoding="utf-8-sig"))
changes = arch_ratchet._changes(parent, child)
reason = arch_ratchet._reason(marker, parent_sha, changes)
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
