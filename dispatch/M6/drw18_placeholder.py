"""DRW-0018 rev1 的占位债。"""

from __future__ import annotations

import json
import pathlib
import re

from codist import review_placeholder as rp
from codist.drawing_schema import drawing_hash

text = pathlib.Path(r"F:\codist\drawings\DRW-0018.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
data = rp.make_placeholder(
    kind="drawing",
    artifact_id="DRW-0018",
    revision=1,
    digest=drawing_hash(block),
    reason="M5C 过渡图：最后一张 @6 图；T01/T02 修两条判据，T03 翻 @7 注册口。评审在 M6 机器化前先落占位债。",
    target_milestone="M5C",
    created_by="supervisor",
    at="2026-11-11T21:28:00+08:00",
)
print(rp.write_placeholder(r"F:\codist", data))
