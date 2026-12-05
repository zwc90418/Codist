"""DRW-0016 rev4 的评审占位（用仓库函数生成，不手写 prompt）。"""

from __future__ import annotations

import json
import pathlib
import re

from codist import review_placeholder as rp
from codist.drawing_schema import drawing_hash

ROOT = pathlib.Path(r"F:\codist")
text = (ROOT / "drawings" / "DRW-0016.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
data = rp.make_placeholder(
    kind="drawing",
    artifact_id="DRW-0016",
    revision=4,
    digest=drawing_hash(block),
    reason="M6 评审工具本体：rev4 做四处调整（pin 换 PRD-0001 rev31 / ARCH-0001 rev17、"
    "认领 REQ-115 的第二条 AC-141、删掉自指的 C-01 并新增 C-05、T02 的 AC-132 对齐 c1…c6）；"
    "只做图纸侧 scope amend，施工与收口留待派工。",
    target_milestone="M6",
    created_by="supervisor",
    at="2026-11-12T23:00:00+08:00",
)
print(rp.write_placeholder(ROOT, data))
print(json.dumps(data, ensure_ascii=False, indent=2))
