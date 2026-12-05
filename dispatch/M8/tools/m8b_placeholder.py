"""为 DRW-0024 rev1 落占位（工具生成，手写 prompt 会被形状门拒）。"""

import json
import pathlib

from codist import review_placeholder

ROOT = pathlib.Path(".")
block = json.loads(pathlib.Path("dispatch/M8/M8B/drawing-block.json").read_text(encoding="utf-8"))
record = review_placeholder.make_placeholder(
    "drawing",
    "DRW-0024",
    1,
    block["confirmation"]["drawing_hash"],
    reason=(
        "M8b 图纸 rev1：评审报告与三透镜、code-bundle、架构五条护城河、教学卡与骨架的施工设计；"
        "已由独立只读干跑核对，正式图纸评审在 M8b 施工后补。"
    ),
    target_milestone="M8",
    created_by="supervisor",
    at="2026-11-23T22:15:00+08:00",
)
path = review_placeholder.write_placeholder(ROOT, record)
print("wrote", path, "hash", block["confirmation"]["drawing_hash"][:16])
