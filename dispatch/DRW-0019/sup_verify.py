"""督导独立核验：DRW-0019 的 scope 与逐 AC 的步骤认领。只读。"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FENCE = "`" * 3


def block(path: Path) -> dict:
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.strip().startswith(FENCE + "codist-drawing"))
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == FENCE)
    return json.loads("\n".join(lines[start + 1:end]))


b = block(ROOT / "drawings" / "DRW-0019.md")
print("revision", b.get("revision"), "schema", b.get("schema"), "milestone", b.get("milestone"))
print("prd", b.get("prd"), "arch", (b.get("architecture") or {}).get("arch"))
scope = b.get("scope") or {}
acs = scope.get("ac_refs") or []
print("scope ac", len(acs), acs)
print("scope req", scope.get("req_refs"))
tasks = b.get("tasks") or []
hit = {a: 0 for a in acs}
cases = 0
for task in tasks:
    for s in task.get("steps") or []:
        blob = json.dumps(s, ensure_ascii=False)
        for a in acs:
            if a in blob:
                hit[a] += 1
        exp = s.get("expect")
        if isinstance(exp, list):
            cases += len(exp)
        elif exp:
            cases += 1
print("tasks", [(t.get("task_id"), len(t.get("steps") or [])) for t in tasks])
print("steps", sum(len(t.get("steps") or []) for t in tasks), "cases", cases)
print("AC 被步骤引用次数:")
for a in sorted(hit, key=lambda x: int(x.split("-")[1])):
    print(" ", a, hit[a])
print("未被任何步骤引用的 AC:", [a for a, n in hit.items() if n == 0])

# DRW-0016 已认领的 23 条不得出现在本图
t16 = block(ROOT / "drawings" / "DRW-0016.md")
s16 = t16.get("scope") or {}
a16 = set(s16.get("ac_refs") or [])
print("\nDRW-0016 ac", len(a16), "本图 ac", len(acs), "交集", sorted(a16 & set(acs)))
print("covered by two drawings:", len(a16 | set(acs)))
