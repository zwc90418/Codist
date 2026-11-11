"""核对 M6 梳理稿引用的评审记录数字（split/keep、记录份数）。"""

from __future__ import annotations

import collections
import json
import pathlib

ROOT = pathlib.Path(r"F:\codist\reviews")
for path in sorted(ROOT.glob("PRD-0001*.review.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    text = json.dumps(data, ensure_ascii=False)
    print(path.name, data.get("schema"), "split=", text.count('"split"'), "keep=", text.count('"keep"'))

schemas = collections.Counter()
for path in ROOT.rglob("*.json"):
    try:
        schemas[json.loads(path.read_text(encoding="utf-8")).get("schema")] += 1
    except Exception:
        schemas["unparsed"] += 1
print(dict(schemas))
