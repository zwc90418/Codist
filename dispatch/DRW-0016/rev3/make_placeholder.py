"""DRW-0016 rev3 的评审占位（用仓库函数生成，不手写 prompt）。"""

from __future__ import annotations

import json
import pathlib
import re

from codist import review_placeholder as rp
from codist.drawing_schema import drawing_hash

ROOT = pathlib.Path(r"F:\codist")
text = (ROOT / "drawings" / "DRW-0016.rev3.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
data = rp.make_placeholder(
    kind="drawing",
    artifact_id="DRW-0016",
    revision=3,
    digest=drawing_hash(block),
    reason="M6 评审工具本体（REQ-131/137…139）：T12 把 P0–P3 共享门落到 review_checks#gates，"
    "接通 dispatch.once、registration、closure 与 CLI review#gates 四个消费面；本图只做图纸侧 repair，"
    "施工与收口留待派工。",
    target_milestone="M6",
    created_by="supervisor",
    at="2026-11-12T21:20:00+08:00",
)
print(rp.write_placeholder(ROOT, data))
print(json.dumps(data, ensure_ascii=False, indent=2))
