"""给 ARCH rev16 落一个占位债（REQ-100），让注册门放行。"""

from __future__ import annotations

import json
import pathlib
import re

from codist import review_placeholder as rp
from codist.arch_schema import content_digest

text = pathlib.Path(r"F:\codist\arch\ARCH-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1))
data = rp.make_placeholder(
    kind="arch",
    artifact_id="ARCH-0001",
    revision=16,
    digest=content_digest(block),
    reason=(
        "M6 评审机器化之前，ARCH rev16 按 REQ-100 落占位债：重钉 PRD rev30、"
        "按 REQ-118 补组件 req_refs、按 REQ-127..139 加 7 个评审模块。"
    ),
    target_milestone="M6",
    created_by="supervisor",
    at="2026-11-11T21:12:00+08:00",
)
path = rp.write_placeholder(r"F:\codist", data)
print(path)
