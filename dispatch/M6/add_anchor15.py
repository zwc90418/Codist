"""给新增的 #15 争议裁决锚点写覆盖判定。"""

from __future__ import annotations

import json
import pathlib

DISCUSS = pathlib.Path(r"F:\codist\reqdiscuss\codist")
DOC = DISCUSS / "2026-11-11-m6-review.md"
coverage = json.loads((DISCUSS / "coverage.json").read_text(encoding="utf-8"))
title = None
index = 0
for line in DOC.read_text(encoding="utf-8").splitlines():
    if line.startswith("## "):
        index += 1
        if index == 15:
            title = line[3:].strip()
coverage["anchors"]["codist/2026-11-11-m6-review#15"] = {
    "title": title,
    "verdict": "prd",
    "target": "REQ-139",
}
(DISCUSS / "coverage.json").write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("anchor 15", title)
