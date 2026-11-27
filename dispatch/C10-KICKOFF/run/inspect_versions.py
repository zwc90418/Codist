"""只读探针 4：PRD 规模、PRD 契约债告警计数、里程碑状态。"""
from __future__ import annotations

import json
import re
from pathlib import Path


def block(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^```codist-[a-z-]+\n(.*?)\n```$", text, re.S | re.M)
    return json.loads(m.group(1))


prd = block(Path("prd/PRD-0001.md"))
print("PRD revision:", prd.get("revision"))
print("PRD reqs:", len(prd.get("requirements", [])), "acceptance:", len(prd.get("acceptance", [])))

arch = block(Path("arch/ARCH-0001.md"))
print("ARCH revision:", arch.get("revision"), "arch_id:", arch.get("arch_id"))

print()
print("closure files:")
for p in sorted(Path("docs/closure").glob("*.json")):
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(" ", p.name, "unreadable", exc)
        continue
    status = d.get("status") or d.get("state") or "?"
    print(f"  {p.name}: status={status} keys={list(d)[:6]}")
