"""打印 rev29 评审记录各段的形状，供 rev30 delta 评审复用。"""

from __future__ import annotations

import json
import pathlib

path = pathlib.Path(r"F:\codist\reviews\PRD-0001.rev29.review.json")
data = json.loads(path.read_text(encoding="utf-8"))


def shape(value, depth=0):
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {shape(v, depth+1)}" for k, v in list(value.items())[:6]) + "}"
    if isinstance(value, list):
        if not value:
            return "[]"
        return f"[{shape(value[0], depth+1)} x{len(value)}]"
    if isinstance(value, str):
        return "str"
    return type(value).__name__


for key in sorted(data):
    print(f"== {key}")
    print("  ", shape(data[key])[:400])
