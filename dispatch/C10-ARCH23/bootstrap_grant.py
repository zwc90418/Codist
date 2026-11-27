"""C10-ARCH23 bootstrap：写首份 ratchet baseline 的 grant.recorded。

只在代码与测试通过后运行；幂等（同 object 只会有一条）。
"""

from __future__ import annotations

import json
from pathlib import Path

from codist.canonical import canonical_bytes
from codist.ledger_store import Ledger

ROOT = Path(".")
BASELINE = "arch/ratchet-baselines/ARCH-0001.rev23.json"
BASELINE_SHA = "c1fc5ccf76d74b502dd02ab692a580f895a32150a2ba3c1d01ef4143a856bba4"
ARCH_ID = "ARCH-0001"
REVISION = 23

raw = (ROOT / BASELINE).read_bytes()
import hashlib
actual = hashlib.sha256(raw).hexdigest()
if actual != BASELINE_SHA:
    raise SystemExit(f"baseline hash mismatch: {actual} != {BASELINE_SHA}")

reason = canonical_bytes({
    "kind": "ratchet_baseline",
    "format": 1,
    "path": BASELINE,
    "parent_sha256": None,
    "sha256": BASELINE_SHA,
    "changes": [],
}).decode("utf-8")

payload = {
    "object": {"kind": "arch", "id": ARCH_ID, "revision": REVISION},
    "reason": reason,
    "expires_at": "2026-12-31T23:59:59+08:00",
    "authorization": "operator@2026-11-20T00:45+08:00:C10-clear-debt#ratchet-bootstrap",
}

event, appended = Ledger(ROOT).record_grant(
    payload, actor={"role": "supervisor", "id": "codist.supervisor"},
)
print("appended", appended)
print("seq", event.get("seq"), "type", event.get("type"))
print("reason", reason)
