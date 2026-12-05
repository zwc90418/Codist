"""为 DRW-0023 rev1 落占位：用工具自己的 make_placeholder 生成（手写 prompt 会被形状门拒）。"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
sys.path.insert(0, str(ROOT / "src"))

from codist import declarations, review_placeholder  # noqa: E402

DOC = ROOT / "drawings" / "DRW-0023.md"


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
    rev = block["revision"]
    digest = block["confirmation"]["drawing_hash"]
    record = review_placeholder.make_placeholder(
        "drawing",
        block["drawing_id"],
        rev,
        digest,
        reason=(
            f"M8a 图纸 rev{rev}：8 个 planned 模块（配置/通道/入口/状态与通知/L1-L2 投影/延迟恢复）的施工设计，"
            "已由独立只读干跑核对；独立评审待首次施工回执后补。"
        ),
        target_milestone="M8",
        created_by="supervisor",
        at="2026-11-23T13:40:00+08:00",
    )
    path = review_placeholder.write_placeholder(ROOT, record)
    print(f"wrote {path} rev={rev} hash={digest[:16]}…")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
