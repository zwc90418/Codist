"""只读探针 6：被引用图在 ref 钉住的 revision 与当前最新 md 的 handover 是否有差异。"""
from __future__ import annotations

import json
import re
from pathlib import Path


def block(path: Path) -> dict | None:
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^```codist-[a-z-]+\n(.*?)\n```$", text, re.S | re.M)
    return json.loads(m.group(1)) if m else None


def handover(d: dict | None):
    return json.dumps((d or {}).get("handover"), ensure_ascii=False, sort_keys=True)


seen = set()
for p in sorted(Path("drawings").glob("DRW-*.md")):
    d = block(p)
    for ep in (d.get("architecture") or {}).get("entrypoints", []) or []:
        r = ep.get("ref")
        if not isinstance(r, dict):
            continue
        key = (r.get("drawing_id"), r.get("revision"))
        if key in seen:
            continue
        seen.add(key)
        did, rev = key
        cur = block(Path(f"drawings/{did}.md"))
        hist = block(Path(f"drawings/archive/{did}.rev{rev}.md"))
        cur_h = handover(cur)
        hist_h = handover(hist) if hist else "<无快照>"
        same = cur_h == hist_h
        print(f"{did}@{rev}  current_rev={cur.get('revision') if cur else '?'}  handover_same={same}")
        if not same:
            print("   pinned:", hist_h)
            print("   latest:", cur_h)
