"""ARCH rev31 的棘轮授权事件（``grant.recorded``）：reason 由 ``arch_ratchet._reason`` 原样算出。

前置：已跑 ``arch31_build.py``（它写了新的基线快照与标记行）。
幂等：同 authorization、同 reason 且**未被撤销**的授权已存在即跳过。

注意两个形状坑（rev30 踩过）：事件 `object` 用 `rev`，payload 里的 `object` 用 `revision`。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

from codist import arch_ratchet  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402

ARCH_ID = "ARCH-0001"
REVISION = 31
CAPABILITY = "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签#ARCH31-ratchet-freeze"
EXPIRES = "2026-12-31T23:59:59+08:00"


def main() -> int:
    root = REPO
    ledger = Ledger(root)
    events = ledger.verified_events()
    marker = arch_ratchet.parse_marker((root / "arch" / "ARCH-0001.md").read_bytes().decode("utf-8"))
    if marker is None:
        raise SystemExit("ARCH 正文里没有基线标记")
    anchor = arch_ratchet.load_registered_anchor(root, events)
    if anchor is None:
        raise SystemExit("找不到已注册的基线锚")
    parent_marker = {"path": anchor[1], "sha256": anchor[2]}
    parent = arch_ratchet._fixed_baseline(root, parent_marker)
    child = arch_ratchet._fixed_baseline(root, marker)
    changes = arch_ratchet._changes(parent, child)
    reason = arch_ratchet._reason(marker, parent_marker["sha256"], changes)
    identity = {"kind": "arch", "id": ARCH_ID, "revision": REVISION}
    event_object = {"kind": "arch", "id": ARCH_ID, "rev": REVISION}
    revoked_seqs = {int((e.get("payload") or {}).get("grant_id", "").split("#", 1)[1])
                    for e in events
                    if e.get("type") == "grant.revoked"
                    and str((e.get("payload") or {}).get("grant_id", "")).startswith("grant.recorded#")}
    for event in events:
        payload = event.get("payload") if isinstance(event.get("payload"), dict) else {}
        if (event.get("type") == "grant.recorded" and event.get("object") == event_object
                and payload.get("object") == identity and payload.get("reason") == reason
                and payload.get("authorization") == CAPABILITY
                and event.get("seq") not in revoked_seqs):
            print(json.dumps({"skipped": True, "seq": event.get("seq")}, ensure_ascii=False))
            return 0
    event = ledger.append(
        "grant.recorded",
        {"role": "supervisor", "id": "codist.supervisor"},
        event_object,
        {"object": identity, "reason": reason, "expires_at": EXPIRES, "authorization": CAPABILITY},
    )
    print(json.dumps({"seq": event.get("seq"), "changes": len(changes),
                      "sample": changes[:6]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
