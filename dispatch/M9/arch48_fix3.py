"""ARCH rev48 授权修正：撤销误发的 1135，按「0 条额度变化」重新授权基线快照。"""

import hashlib
import json
from datetime import datetime
from pathlib import Path

from codist import arch_ratchet, ledger_store

ROOT = Path(".")
RATCHET = ROOT / "arch" / "ratchet.json"
REV = 48
CAPABILITY = "operator@2026-11-29:unattended-closeout#ARCH48"
AT = datetime.now().astimezone().isoformat(timespec="seconds")

digest = hashlib.sha256(RATCHET.read_bytes()).hexdigest()
parent_sha = "36e62fb4c9e58d0535b761cd220ad2bf49371aae181499f45323308b562dc1d0"
marker = {"path": f"arch/ratchet-baselines/ARCH-0001.rev{REV}.json", "sha256": digest}
reason = arch_ratchet._reason(marker, parent_sha, [])
ledger = ledger_store.Ledger(ROOT)

revoked = ledger.append(
    "grant.revoked",
    {"id": "codist.supervisor", "role": "supervisor"},
    {"id": "ARCH-0001", "kind": "arch", "rev": REV},
    {
        "grant_id": "grant.recorded#1135",
        "capability_ref": "grant.recorded#1135",
        "reason": "核错：7 个模块均在 LINE_LIMIT 以内，不需要棘轮例外条目；原授权描述 7 条增额但实际零变化，撤销后按零变化重新授权。",
    },
    at=AT,
)
grant = ledger.append(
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
print("revoked", revoked["seq"], "grant", grant["seq"], "changes", [], "sha", digest[:12])
