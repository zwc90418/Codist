"""给 MILESTONES rev21 落占位债，解除注册门的评审缺口。"""

from __future__ import annotations

import json
import pathlib
import re

from codist import review_placeholder as rp
from codist.canonical import content_hash

text = pathlib.Path(r"F:\codist\docs\MILESTONES.draft.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-milestones\n(.*?)\n```", text, re.S).group(1))
digest = content_hash(block)
data = rp.make_placeholder(
    kind="milestones",
    artifact_id="MILESTONES",
    revision=21,
    digest=digest,
    reason=(
        "M6 评审机器化之前，计划 rev21（M5C/M6/M7/M8）按 REQ-100 落占位债；"
        "评审与影响面裁决另记 arch/impacts 与 dispatch/M6。"
    ),
    target_milestone="M6",
    created_by="supervisor",
    at="2026-11-11T21:22:00+08:00",
)
print(rp.write_placeholder(r"F:\codist", data))
