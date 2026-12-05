"""按块里的 revision 落占位（rev 从 block 读）。"""

import json
import pathlib
from datetime import datetime, timedelta, timezone

from codist import review_placeholder

ROOT = pathlib.Path(".")
block = json.loads(pathlib.Path("dispatch/M8/M8B/drawing-block.json").read_text(encoding="utf-8"))
rev = block["revision"]
now = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
record = review_placeholder.make_placeholder(
    "drawing",
    block["drawing_id"],
    rev,
    block["confirmation"]["drawing_hash"],
    reason=(
        "M8b 图纸 rev%d：评审报告与三透镜、code-bundle、架构五条护城河、教学卡与骨架的施工设计；"
        "已由独立只读干跑核对，正式图纸评审在 M8b 施工后补。" % rev
    ),
    target_milestone="M8",
    created_by="supervisor",
    at=now,
)
path = review_placeholder.write_placeholder(ROOT, record)
print("wrote", path, "rev", rev, "hash", block["confirmation"]["drawing_hash"][:12])
