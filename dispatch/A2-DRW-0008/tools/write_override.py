"""写 A② 的重开授权：DRW-0008 从 @5 rev4 起出 rev5 并迁 codist/drawing@7。

只追加一条 ``operator.override``（M2 已收口，重开需要它），不改别的事件。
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
        "A②：M2 已收口后重开 DRW-0008（@5 rev4，pin PRD rev17，无 ARCH pin），迁到 "
        "codist/drawing@7 并重钉 PRD rev33 / ARCH rev19；旧图没有 codist/review@2 评审记录，"
        "本轮补一条真实独立评审。不改验收语义（REQ-82/83/84/85、AC-101/102/103/104 与任务划分不变），"
        "只补 @7 要求的判据与证据。"
    ),
    "scope": {"drawing_id": "DRW-0008", "revision": 5},
}


def main() -> int:
    ledger = Ledger(ROOT)
    event = ledger.append(
        "operator.override",
        {"id": "operator", "role": "supervisor"},
        {"id": "DRW-0008", "kind": "drawing", "rev": 5},
        PAYLOAD,
    )
    print(json.dumps({k: event[k] for k in ("seq", "type", "object", "hash")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
