"""只读：打印 ARCH 的模块/层与入口，用于确认 doctor 依赖方向与能力枚举。"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))

from codist.checklist import enumerate_inventory  # noqa: E402

root = Path(__file__).resolve().parents[4]
text = (root / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
match = re.search(r"```codist-arch\s*\n(.*?)\n```", text, re.S)
assert match is not None
block = json.loads(match.group(1))
print("keys:", sorted(block))
for mod in block.get("modules", []):
    print(mod.get("id"), "|", mod.get("layer"), "|", mod.get("path_prefix"))
print("--- inventory size:", len(enumerate_inventory(root)))
for item in enumerate_inventory(root):
    if item.startswith("cli:codist.doctor") or item.startswith("cli:codist.plan") \
            or item.startswith("cli:codist.rules"):
        print(" ", item)
