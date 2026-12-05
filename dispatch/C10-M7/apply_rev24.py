"""Apply rev24 candidate: baseline, ARCH draft, and bootstrap grant."""

from __future__ import annotations

import json
from pathlib import Path

from codist.ledger_store import Ledger

ROOT = Path(".")
META = json.loads((ROOT / "dispatch/C10-M7/rev24-meta.json").read_text(encoding="utf-8"))
OUT = ROOT / "dispatch/C10-M7"


def main() -> int:
    (ROOT / "arch/ratchet-baselines/ARCH-0001.rev24.json").write_bytes(
        (OUT / "ARCH-0001.rev24.baseline.json").read_bytes()
    )
    (ROOT / "arch/ratchet.json").write_bytes((OUT / "ARCH-0001.rev24.baseline.json").read_bytes())
    (ROOT / "arch/ARCH-0001.md").write_bytes((OUT / "ARCH-0001.rev24.draft.md").read_bytes())
    payload = {
        "object": {"kind": "arch", "id": "ARCH-0001", "revision": 24},
        "reason": META["reason"],
        "expires_at": "2026-12-31T23:59:59+08:00",
        "authorization": "operator@2026-11-20T00:45+08:00:C10-clear-debt#m7-capacity",
    }
    event, created = Ledger(ROOT).record_grant(
        payload, actor={"role": "supervisor", "id": "codist.supervisor"}
    )
    print("grant", event["seq"], "created", created)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
