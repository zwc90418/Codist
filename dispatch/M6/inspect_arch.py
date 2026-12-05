"""打印 ARCH-0001 机器块的组件、模块与层，供 rev16 补 req_refs。"""

from __future__ import annotations

import json
import pathlib
import re

text = pathlib.Path(r"F:\codist\arch\ARCH-0001.md").read_text(encoding="utf-8")
match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
print("keys", sorted(block.keys()))
print("prd", block.get("prd"))
for comp in block.get("components", []):
    print(comp.get("id"), "|", (comp.get("responsibility") or "")[:60], "|", comp.get("req_refs"))
print("modules", len(block.get("modules", [])))
print([m.get("id") for m in block.get("modules", [])][:40])
