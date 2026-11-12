"""RUN6 / RUN7 图纸结构对照：同一套统计口径。只读。"""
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


def stats(path: Path) -> dict:
    b = block(path)
    tasks = b.get("tasks") or []
    steps = [s for t in tasks for s in (t.get("steps") or [])]
    arts = [a for t in tasks for a in (t.get("artifacts") or t.get("deliverables") or [])]
    scope = b.get("scope") or {}
    acs = scope.get("ac_refs") or []
    cases = 0
    negatives = []
    for s in steps:
        exp = s.get("expect")
        if isinstance(exp, list):
            cases += len(exp)
        elif exp:
            cases += 1
        neg = s.get("negative") or s.get("negatives") or []
        if isinstance(neg, dict):
            neg = [neg]
        for n in neg:
            if isinstance(n, dict):
                negatives.append((s.get("step_id"), n.get("code") or n.get("expect_code")))
    intents = Counter(s.get("intent") for s in steps)
    return {
        "path": str(path),
        "revision": b.get("revision"),
        "tasks": len(tasks),
        "steps": len(steps),
        "intents": dict(intents),
        "artifacts": len(arts),
        "artifact_owners": dict(Counter(a.get("owner") for a in arts)),
        "acs": len(acs),
        "reqs": len(scope.get("req_refs") or []),
        "cases": cases,
        "wiring": len((b.get("architecture") or {}).get("wiring") or []),
        "entrypoints": len((b.get("architecture") or {}).get("entrypoints") or []),
        "negatives": len(negatives),
        "negative_codes": dict(Counter(c for _s, c in negatives)),
        "fixtures": len(b.get("fixtures") or []),
    }


for arg in sys.argv[1:]:
    print(json.dumps(stats(Path(arg)), ensure_ascii=False, indent=1, sort_keys=True))
