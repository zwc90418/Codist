"""把评审者给的 biz/break evidence 规范成合同要求的字符串数组（内容不变，只改形状）。

`arch_rubric._has_lens_evidence` 只认「非空字符串」或「含非空字符串的数组」；评审者按我 prompt 里
写的 `{"observation": ...}` 对象作答，内容是对的、形状不合合同。这里只做**形状归一**：
保留每条 observation 的文本，不新增、不改写、不删减。
"""

from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path("src").resolve()))

REVIEW = pathlib.Path(sys.argv[1])
block = json.loads(REVIEW.read_text(encoding="utf-8"))
lenses = ((block.get("rubric") or {}).get("lenses") or {})
changed = []
for name in ("biz", "break"):
    section = lenses.get(name)
    if not isinstance(section, dict):
        continue
    raw = section.get("evidence")
    if not isinstance(raw, list):
        continue
    flat = []
    for item in raw:
        if isinstance(item, str):
            flat.append(item)
        elif isinstance(item, dict) and isinstance(item.get("observation"), str) and item["observation"].strip():
            flat.append(item["observation"].strip())
    if flat and flat != raw:
        section["evidence"] = flat
        changed.append(name)
if not changed:
    print("无需归一（或形状已合法）")
else:
    REVIEW.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("归一:", ", ".join(changed))
