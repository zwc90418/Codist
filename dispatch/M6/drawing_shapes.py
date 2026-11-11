"""打印一份已注册 @6 图纸的关键字段形状，供 DRW-0018 生成器照抄。"""

from __future__ import annotations

import json
import pathlib
import re

path = pathlib.Path(r"F:\codist\drawings\DRW-0016.md")
text = path.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
block = json.loads(match.group(1))
print("top", sorted(block))
print("scope", json.dumps(block["scope"], ensure_ascii=False)[:300])
print("prd", json.dumps(block["prd"], ensure_ascii=False)[:300])
print("arch", json.dumps(block.get("arch"), ensure_ascii=False)[:200])
arch = block["architecture"]
print("arch keys", sorted(arch))
print("ceilings", json.dumps(arch["ceilings"], ensure_ascii=False)[:200])
print("layer0", json.dumps(arch["layers"][0], ensure_ascii=False)[:260])
print("module0", json.dumps(arch["modules"][0], ensure_ascii=False)[:260])
print("ep0", json.dumps(arch["entrypoints"][0], ensure_ascii=False)[:400])
print("wire0", json.dumps(arch["wiring"][0], ensure_ascii=False)[:400])
print("forbidden", json.dumps(block["forbidden"], ensure_ascii=False)[:200])
task = block["tasks"][0]
print("task keys", sorted(task))
print("steps0", json.dumps(task["steps"][0], ensure_ascii=False)[:400])
print("deliverable0", json.dumps(task["deliverables"][0], ensure_ascii=False)[:300])
print("expected0", json.dumps(task["expected"][0], ensure_ascii=False)[:300])
print("traces", json.dumps(task["traces"], ensure_ascii=False)[:300])
print("touches", json.dumps(task["touches"], ensure_ascii=False)[:200])
print("declarations", json.dumps(task["declarations"], ensure_ascii=False)[:600])
print("determinism", json.dumps(task["declarations"].get("determinism"), ensure_ascii=False)[:400])
print("error_taxonomy", json.dumps(task["declarations"].get("error_taxonomy"), ensure_ascii=False)[:400])
print("done_when", json.dumps(task["done_when"], ensure_ascii=False)[:300])
print("prerequisite", json.dumps(task["prerequisite"], ensure_ascii=False)[:200])
