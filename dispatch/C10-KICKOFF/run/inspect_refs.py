"""只读探针 5：哪些已注册图纸带 ref 入口（引用既有入口），以及注册顺序。"""
from __future__ import annotations

import json
import re
from pathlib import Path


def block(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^```codist-[a-z-]+\n(.*?)\n```$", text, re.S | re.M)
    return json.loads(m.group(1))


# ledger 中每张图的 drawing.validated 首个/最新 seq
seq = {}
for line in Path("ledger/current.jsonl").read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    ev = json.loads(line)
    if ev.get("type") == "drawing.validated":
        did = ev["object"]["id"]
        seq[did] = (ev["seq"], ev["object"]["rev"])

for p in sorted(Path("drawings").glob("DRW-*.md")):
    try:
        b = block(p)
    except Exception as exc:  # noqa: BLE001
        print(p.name, "unreadable", exc)
        continue
    refs = []
    for ep in (b.get("architecture") or {}).get("entrypoints", []) or []:
        r = ep.get("ref")
        if isinstance(r, dict):
            refs.append(f"{ep.get('id')}->{r.get('drawing_id')}@{r.get('revision')}")
    if refs:
        s = seq.get(b.get("drawing_id"), ("?", "?"))
        print(f"{b.get('drawing_id')} rev{b.get('revision')} validated_seq={s[0]} refs={refs}")
