"""写 A② 的重开授权：DRW-0007 从 @5 rev3 起出 rev4 并迁 codist/drawing@7。

只追加一条 ``operator.override``（M2 已收口，重开需要它）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from codist.ledger_store import Ledger  # noqa: E402

CAPABILITY_REF = "operator@2026-11-18T17:25+08:00:A2-old-drawings#milestone-override"

PAYLOAD = {
    "capability_ref": CAPABILITY_REF,
    "reason": (
        "A②：M2 已收口后重开 DRW-0007（@5 rev3，pin PRD rev17，无 ARCH pin），迁到 "
        "codist/drawing@7 并重钉 PRD rev33 / ARCH rev19；旧图没有 codist/review@2 评审记录，"
        "本轮补一条真实独立评审。不改验收语义（REQ-76/77、AC-95/96 与 7 个任务划分不变），"
        "只补 @7 要求的判据与证据，并逐分句对账 AC-95/AC-96。"
    ),
    "scope": {"drawing_id": "DRW-0007", "revision": 4},
}


def main() -> int:
    ledger = Ledger(ROOT)
    event = ledger.append(
        "operator.override",
        {"id": "operator", "role": "supervisor"},
        {"id": "DRW-0007", "kind": "drawing", "rev": 4},
        PAYLOAD,
    )
    print(json.dumps({k: event[k] for k in ("seq", "type", "object", "hash")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
