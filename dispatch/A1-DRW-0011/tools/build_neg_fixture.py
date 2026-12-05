"""Build the closed-drawing dispatch fixture used by DRW-0011 rev2 wiring negatives.

The fixture is a minimal repo root: one ledger with a ``drawing.closed`` event for
``DRW-9999``, a dispatch spec targeting ``DRW-9999/T01`` and its prompt file.  It is
used by W-08/W-09 to prove that ``flow dispatch`` refuses **before** writing the
``dispatch.requested``/``dispatch.ended`` pair (``E_SCOPE_FROZEN``, exit 2).

Run from the repo root::

    py dispatch/A1-DRW-0011/tools/build_neg_fixture.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import ledger_store  # noqa: E402

FIXTURE = ROOT / "dispatch" / "A1-DRW-0011" / "neg" / "closed-drawing"
ACTOR = {"role": "validator", "id": "codist.drawing"}
AT = "2026-11-18T02:55:00.000Z"
DRAWING_HASH = "0" * 64


def main() -> int:
    fixture = FIXTURE
    ledger_dir = fixture / "ledger"
    ledger_dir.mkdir(parents=True, exist_ok=True)
    # Rebuild from scratch: the fixture only carries the one closed event.
    for name in ("current.jsonl", "HEAD.json", ".lock"):
        path = ledger_dir / name
        if path.exists():
            path.unlink()
    prompt = fixture / "prompt.md"
    prompt.write_text(
        "# 已收口图的派工夹具\n\n"
        "这个根只用来证明：已收口的图再派工必须被拒（E_SCOPE_FROZEN），"
        "且一条 dispatch.requested 都不落。\n",
        encoding="utf-8",
        newline="\n",
    )
    spec = {
        "schema": "codist/dispatch-spec@1",
        "dispatch_id": "D-CLOSED-0001",
        "kind": "worker",
        "target": "DRW-9999/T01",
        "runner": {"channel": "local", "vendor": "offline", "model": "fixture-worker"},
        "timeout_s": 60,
        "prompt": {"path": "prompt.md"},
        "command": ["{python}", "-c", "print('should not run')"],
    }
    (fixture / "dispatch.json").write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    ledger = ledger_store.Ledger(fixture)
    ledger.append(
        "drawing.closed",
        ACTOR,
        {"kind": "drawing", "id": "DRW-9999"},
        {
            "drawing_id": "DRW-9999",
            "revision": 1,
            "drawing_hash": DRAWING_HASH,
            "reason": "DRW-0011 rev2 W-08/W-09 的已收口夹具",
            "capability_ref": "operator@2026-11-18T02:50+08:00:A1-continue-DRW-0011#milestone-override",
            "scope": [],
            "handover": [],
        },
        at=AT,
    )
    print(f"fixture: {fixture}")
    print(f"events: {len(ledger.verified_events())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
