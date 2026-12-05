"""只读探针 2：旧图整仓 discover 证据的准确位置。"""
from __future__ import annotations

import json
import re
from pathlib import Path


def block_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^```codist-[a-z-]+\n(.*?)\n```$", text, re.S | re.M)
    return m.group(1) if m else ""


for n in ("0001", "0002", "0003", "0004", "0014"):
    p = Path(f"drawings/DRW-{n}.md")
    raw = block_text(p)
    print(f"== DRW-{n} ==")
    print("  'discover' in machine block:", raw.count("discover"))
    data = json.loads(raw)
    for task in data.get("tasks", []):
        tid = task.get("task_id")
        hits = []
        for field in ("steps", "done_when", "expected", "evidence"):
            val = task.get(field)
            if val is None:
                continue
            s = json.dumps(val, ensure_ascii=False)
            if "discover" in s:
                hits.append(field)
        if hits:
            print(f"  {tid}: {hits}")
    # show one step shape
    t0 = data["tasks"][0]
    print("  task fields:", list(t0))
    st = t0.get("steps")
    if st:
        print("  first step:", json.dumps(st[0], ensure_ascii=False)[:300])
