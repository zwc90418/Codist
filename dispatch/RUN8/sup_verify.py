"""RUN8 督导独立核验：入口/负例/AC 覆盖与门禁事实。只读。"""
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


b = block(Path(sys.argv[1]))
arch = b.get("architecture") or {}
print("revision", b.get("revision"), "schema", b.get("schema"))
print("prd", b.get("prd"), "\narch", arch.get("arch"))
print("\n== entrypoints ==")
for ep in arch.get("entrypoints") or []:
    e2e = ep.get("e2e") or {}
    print(f"{ep.get('id')} | invoke={ep.get('invoke')} | e2e={e2e.get('cmd')} | covers={e2e.get('covers')}")
print("\n== wiring negatives ==")
neg = Counter()
for w in arch.get("wiring") or []:
    n = w.get("negative") or {}
    neg[n.get("error_code")] += 1
    print(f"{w.get('id')} {w.get('from')} -> {w.get('to')} | code={n.get('error_code')} | exit={n.get('expect_exit')} | cmd={(n.get('cmd') or '')[:60]}")
print("\nnegative code distribution:", dict(neg))
print("\n== scope/case ==")
scope = b.get("scope") or {}
print("req", len(scope.get("req_refs") or []), "ac", len(scope.get("ac_refs") or []))
steps = [s for t in b.get("tasks") or [] for s in (t.get("steps") or [])]
print("tasks", len(b.get("tasks") or []), "steps", len(steps),
      "intents", dict(Counter(s.get("intent") for s in steps)))
