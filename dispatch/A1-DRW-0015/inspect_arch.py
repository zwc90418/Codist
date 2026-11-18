"""只读探针：核对 ARCH-0001 当前正文 hash、层/模块表与账本事件。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_schema  # noqa: E402
from codist.drawing_arch_pin import arch_hash  # noqa: E402
from codist.ledger_store import events as read_events  # noqa: E402


def main() -> int:
    text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    block, findings = arch_schema.parse(text)
    print("parse findings", findings)
    print("arch_id", block.get("arch_id"), "revision", block.get("revision"))
    print("arch_hash", arch_hash(block))
    print("layers:")
    for layer in block.get("layers") or []:
        print(json.dumps(layer, ensure_ascii=False))
    print("modules:")
    for module in block.get("modules") or []:
        print(json.dumps(module, ensure_ascii=False))
    print("ledger arch.registered events:")
    try:
        events = read_events(ROOT)
    except Exception as exc:  # noqa: BLE001
        print("read_events failed", exc)
        events = []
    for event in events:
        if event.get("type") == "arch.registered":
            payload = event.get("payload") or {}
            print(
                event.get("seq"),
                payload.get("arch_id"),
                payload.get("revision"),
                payload.get("arch_hash"),
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

