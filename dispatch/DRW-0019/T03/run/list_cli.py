"""只读：按模块打印已实现 CLI 的子命令与开关（写 skill 片时只能用这里列出的）。"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "src"))

from codist.checklist import enumerate_inventory  # noqa: E402

grouped: dict[str, list[str]] = defaultdict(list)
for item in enumerate_inventory(Path(__file__).resolve().parents[4]):
    if not item.startswith("cli:"):
        continue
    body = item[len("cli:"):]
    module = body.split("#", 1)[0]
    grouped[module].append(body.split("#", 1)[1] if "#" in body else "")
for module in sorted(grouped):
    print(module, "->", sorted(item for item in grouped[module] if item))
