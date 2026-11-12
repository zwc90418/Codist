"""只读：打印账本里 ARCH-0001 / PRD-0001 / milestones.confirmed 的最近事实。

仓库根从脚本位置推导（dispatch/PIN-REV31/<本文件> → parents[2]），可用 --root 覆盖。
"""

from __future__ import annotations

import argparse
import json
import pathlib

from codist.ledger_store import Ledger

ROOT = pathlib.Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="账本事实（只读）")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)
    root = pathlib.Path(args.root).resolve()

    events = list(Ledger(root).verified_events())
    print("events", len(events))
    for event in events[-5:]:
        print("seq", event.get("seq"), "type", event.get("type"),
              "object", event.get("object"))

    print("--- arch.registered tail")
    for event in events:
        payload = event.get("payload") or {}
        if event.get("type") != "arch.registered" or payload.get("arch_id") != "ARCH-0001":
            continue
        print("seq", event.get("seq"), "rev", payload.get("revision"),
              "hash", payload.get("arch_hash"))

    print("--- milestones.confirmed tail")
    for event in events:
        payload = event.get("payload") or {}
        if event.get("type") != "milestones.confirmed":
            continue
        print("seq", event.get("seq"), "object", event.get("object"),
              "payload", json.dumps(payload, ensure_ascii=False))

    print("--- registry")
    registry = json.loads((root / "arch" / "REGISTRY.json").read_text(encoding="utf-8"))
    print(json.dumps(registry, ensure_ascii=False, indent=2)[:1500])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
