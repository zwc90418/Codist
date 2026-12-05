"""列出新文档里的 claims 条目与其当前判定，便于按锚点批量判定。"""

from __future__ import annotations

import json
import pathlib

CLAIMS = pathlib.Path(r"F:\codist\reqdiscuss\codist\claims.json")
data = json.loads(CLAIMS.read_text(encoding="utf-8"))
items = data["claims"]
new_docs = ("2026-11-11-m5c-drawing-contract", "2026-11-11-m6-review")
for key in sorted(items):
    if any(doc in key for doc in new_docs):
        item = items[key]
        print(key)
        print("  verdict:", item.get("verdict"), "| kind:", item.get("kind"), "| basis:", item.get("basis"))
        print("  text:", (item.get("text") or "")[:90].replace("\n", " "))
