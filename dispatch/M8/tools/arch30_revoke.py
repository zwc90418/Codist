"""撤掉本次未使用的 rev30 授权（ARCH rev30 顺延到 M8 收口批），并把 ARCH 侧改动复位。"""

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "src"))

from codist.ledger_store import Ledger  # noqa: E402

CAPABILITY = "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签#ratchet-rebaseline-rev30"


def main() -> int:
    ledger = Ledger(REPO)
    events = ledger.verified_events()
    targets = [e for e in events if e.get("type") == "grant.recorded"
               and (e.get("object") or {}).get("id") == "ARCH-0001"
               and (e.get("object") or {}).get("rev") == 30
               and (e.get("payload") or {}).get("authorization") == CAPABILITY]
    if not targets:
        print(json.dumps({"skip": "no rev30 grant"}, ensure_ascii=False))
        return 0
    revoked = [e.get("seq") for e in events if e.get("type") == "grant.revoked"
               and CAPABILITY in json.dumps(e.get("payload") or {}, ensure_ascii=False)]
    out = []
    for grant in targets:
        grant_id = f"grant.recorded#{grant['seq']}"
        if grant_id in revoked:
            continue
        event = ledger.append(
            "grant.revoked",
            {"role": "supervisor", "id": "codist.supervisor"},
            dict(grant.get("object") or {}),
            {"grant_id": grant_id, "reason": "ARCH rev30 顺延到 M8 收口批（含 13 模块转正与收紧），本次授权未被使用",
             "capability_ref": CAPABILITY},
            cause_seq=grant["seq"],
        )
        out.append({"revoked": grant_id, "seq": event.get("seq")})
    print(json.dumps({"grant_seqs": [g["seq"] for g in targets], "revoked": out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
