"""T05 收据用的三方 pin 对照表（只读真实账本与真实文件，不写任何东西）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist import arch_impact, milestones, prd  # noqa: E402
from codist.canonical import prd_hash  # noqa: E402
from codist.ledger_store import Ledger  # noqa: E402


def main() -> int:
    events = Ledger(ROOT).verified_events()
    latest = arch_impact.latest_prd_rev(events, "PRD-0001")
    print(f"账本事件数：{len(events)}  latest_prd_rev={latest}")
    print()
    print("| 口径 | 来源 | revision | hash | 账本 seq |")
    print("|---|---|---|---|---|")
    for event in events:
        kind = event.get("type")
        payload = event.get("payload") or {}
        if kind == "prd.registered" and payload.get("revision") in (27, 28):
            print(f"| PRD 账本 | prd.registered | rev{payload['revision']} | "
                  f"`{payload.get('prd_hash')}` | {event.get('seq')} |")
        if kind == "arch.registered" and payload.get("revision") in (13, 14):
            pin = payload.get("prd") or {}
            print(f"| ARCH 账本 | arch.registered | rev{payload['revision']} | "
                  f"`{payload.get('arch_hash')}`（prd pin rev{pin.get('rev')} "
                  f"`{pin.get('hash')}`） | {event.get('seq')} |")
    plan = json.loads((ROOT / "docs" / "plan.milestones.json").read_text(encoding="utf-8"))
    draft_block, _ = milestones.parse_document(
        (ROOT / "docs" / "MILESTONES.draft.md").read_text(encoding="utf-8"))
    prd_block, _ = prd.read_document(ROOT / "prd" / "PRD-0001.md")
    print(f"| 已确认计划 | docs/plan.milestones.json | rev{plan['prd']['rev']} | "
          f"`{plan['prd']['hash']}` | — |")
    print(f"| 计划工作稿 | docs/MILESTONES.draft.md | rev{draft_block['prd']['rev']} | "
          f"`{draft_block['prd']['hash']}` | — |")
    print(f"| PRD 工作稿 | prd/PRD-0001.md | rev{prd_block['revision']} | "
          f"`{prd_hash(prd_block)}` | — |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
