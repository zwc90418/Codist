"""打印 ARCH 层/模块/确认的形状。"""

from __future__ import annotations

import json
import pathlib
import re

text = pathlib.Path(r"F:\codist\arch\ARCH-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1))
print("layer0", json.dumps(block["layers"][0], ensure_ascii=False)[:300])
print("module0", json.dumps(block["modules"][0], ensure_ascii=False)[:500])
print("module ids", [m.get("id") for m in block["modules"]][-12:])
print("conf", json.dumps(block.get("confirmation"), ensure_ascii=False)[:400])
print("state", str(block.get("current_state"))[:160])
