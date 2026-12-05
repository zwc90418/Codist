"""Build DRW-0046 draft: DRW-0044 的引脚对齐后继版（PRD rev47 / ARCH rev48）。"""

import json
import pathlib
import re
import sys

root = pathlib.Path(".").resolve()
sys.path.insert(0, "src")
from codist import drawing_schema  # noqa: E402

src = root / "drawings/DRW-0044.md"
text = src.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
block = json.loads(match.group(1))
print("source id/rev:", block["drawing_id"], block["revision"])
print("traces sample:", json.dumps(block["tasks"][0].get("traces"), ensure_ascii=False)[:300])

block["drawing_id"] = "DRW-0046"
block["revision"] = 1
block["title"] = "M9 修复：评审/债务/透镜 8 条 P2（DRW-0044 的引脚对齐后继版）"
block["prd"] = {"id": "PRD-0001", "rev": 47,
                "hash": "71a06c7ec40ebb6caaf55e0275a4fb045fd86f8bb7c95502084fe720d1739ae9"}
block["architecture"] = {**(block.get("architecture") or {}),
                         "arch": {"arch_id": "ARCH-0001", "revision": 48,
                                  "hash": "ff416d9bf411f292f0406902ccad5f172be92268c9415a229ac7335872363673"}}
block.pop("confirmation", None)
for task in block["tasks"]:
    traces = task.get("traces")
    if isinstance(traces, dict) and isinstance(traces.get("prd"), dict):
        traces["prd"] = {"id": block["prd"]["id"], "rev": block["prd"]["rev"], "hash": block["prd"]["hash"]}
        print("patched traces of", task["task_id"], "->", traces["prd"]["rev"])

body = json.dumps(block, ensure_ascii=False, indent=2)
prose = text[: match.start(0)]
head_prose = """# DRW-0046 M9 修复：评审/债务/透镜 8 条 P2（DRW-0044 的引脚对齐后继版）

> rev1：`DRW-0044` 在 PRD rev44/47 与 ARCH rev48 之前注册，引脚停在 (PRD rev43, ARCH rev47)，
> 按督导的引脚判据无法激活；本图沿用它的任务块与禁写集，只把权威引脚对齐到当前
> (PRD rev47, ARCH rev48)，冲击锥 (43,47)->(47,48) 已 complete。`DRW-0044` 不激活、不重复施工。
"""
# 保留原文件在标题之后的其余说明段落（首个 ``` 之前的内容去掉旧标题行）
rest = prose.split("\n", 1)[1] if "\n" in prose else ""
draft = head_prose + "\n" + rest.lstrip("\n") + "\n```codist-drawing\n" + body + "\n```\n"
dst = root / "dispatch/M9/DRAW-0046/DRW-0046.draft.md"
dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text(draft, encoding="utf-8", newline="\n")
print("draft:", dst, dst.stat().st_size, "B")
print("drawing_hash:", drawing_schema.drawing_hash(block))
