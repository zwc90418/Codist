"""四张图的证据形状对照：RUN7 / RUN8 / DRW-0016 rev4 / DRW-0019 rev3。

只读。口径：入口、接线负例、步骤与 case、red/green 分布。
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

FENCE = "`" * 3


def block(path: Path) -> dict:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip().startswith(FENCE + "codist-drawing"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == FENCE)
    return json.loads("\n".join(lines[start + 1:end]))


def describe(label: str, path: Path) -> dict:
    b = block(path)
    arch = b.get("architecture") or {}
    eps = arch.get("entrypoints") or []
    wiring = arch.get("wiring") or []
    tasks = b.get("tasks") or []
    steps = [s for t in tasks for s in (t.get("steps") or [])]
    same = 0
    covers = 0
    test_ep = 0
    for ep in eps:
        invoke = ep.get("invoke") or ""
        e2e = ep.get("e2e") or {}
        e2e_cmd = e2e.get("cmd") or ""
        if e2e.get("covers"):
            covers += 1
        elif e2e_cmd and e2e_cmd.strip() == invoke.strip():
            same += 1
        if "-m unittest" in e2e_cmd or "-m pytest" in e2e_cmd:
            test_ep += 1
    neg_codes = Counter()
    for w in wiring:
        n = w.get("negative") or {}
        neg_codes[n.get("error_code") or "<none>"] += 1
    cases = 0
    for s in steps:
        exp = s.get("expect")
        cases += len(exp) if isinstance(exp, list) else (1 if exp else 0)
    return {
        "label": label,
        "revision": b.get("revision"),
        "tasks": len(tasks),
        "steps": len(steps),
        "intents": dict(Counter(s.get("intent") for s in steps)),
        "acs": len((b.get("scope") or {}).get("ac_refs") or []),
        "cases": cases,
        "entrypoints": len(eps),
        "ep_same_cmd": same,
        "ep_covers": covers,
        "ep_test_cmd": test_ep,
        "wiring": len(wiring),
        "neg_total": sum(neg_codes.values()),
        "neg_distinct_codes": len(neg_codes),
        "neg_top": neg_codes.most_common(4),
    }


rows = [
    describe("RUN7 (rev3)", Path(r"E:\codist_run7\drawings\DRW-0001.md")),
    describe("RUN8 (rev4)", Path(r"E:\codist_run8\drawings\DRW-0001.md")),
    describe("DRW-0016 rev4", Path("drawings/DRW-0016.md")),
    describe("DRW-0019 rev3", Path("drawings/DRW-0019.md")),
]

keys = ["revision", "tasks", "steps", "intents", "acs", "cases", "entrypoints",
        "ep_same_cmd", "ep_covers", "ep_test_cmd", "wiring", "neg_total",
        "neg_distinct_codes", "neg_top"]
print("| 项 | " + " | ".join(r["label"] for r in rows) + " |")
print("|---|" + "---|" * len(rows))
for k in keys:
    print(f"| {k} | " + " | ".join(str(r[k]) for r in rows) + " |")
