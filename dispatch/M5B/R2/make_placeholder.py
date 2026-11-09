"""为 DRW-0017 rev1 写评审占位（首次注册前置）。"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from codist import review_placeholder  # noqa: E402
from codist.declarations import drawing_hash  # noqa: E402

import build_drw0017  # noqa: E402


def main() -> int:
    digest = drawing_hash(build_drw0017.BLOCK)
    placeholder = review_placeholder.make_placeholder(
        "drawing", "DRW-0017", 1, digest,
        reason="DRW-0017 rev1：M5B 七条新静态规则（REQ-117…123 / AC-142…148）；"
               "施工前先占位，评审结论另落 reviews/DRW-0017.rev1.review.json。",
        target_milestone="M5B",
        created_by="supervisor",
        at="2026-11-09T20:45:00+08:00",
    )
    path = review_placeholder.write_placeholder(ROOT, placeholder)
    print("drawing hash", digest, "->", path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
