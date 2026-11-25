"""给 docs/PORTABILITY-EXEMPTIONS.json 追加 DRW-0028 的反例清单豁免（幂等）。"""

import json
from pathlib import Path

PATH = Path(r"F:\codist\docs\PORTABILITY-EXEMPTIONS.json")
data = json.loads(PATH.read_text(encoding="utf-8"))
REASON = (
    "图纸正文在列举「简报不得含哪些本机路径形态」时写出了 POSIX 家目录与挂载点字面量"
    "（/home/、/Users/、/mnt/），它是反例清单而不是真实机器路径；"
    "rev1 的机器块快照与归档副本同样如此。到期重扫；若该图将来 amend，优先改成通用措辞而不是续期。"
)
NEW = [
    {"path": "drawings/DRW-0028.md", "reason": REASON, "due": "2027-03-31"},
    {"path": "drawings/DRW-0028.rev1.json", "reason": REASON, "due": "2027-03-31"},
    {"path": "drawings/archive/DRW-0028.rev1.md", "reason": REASON, "due": "2027-03-31"},
]
have = {entry.get("path") for entry in data["entries"]}
added = 0
for entry in NEW:
    if entry["path"] not in have:
        data["entries"].append(entry)
        added += 1
PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("added", added, "| total", len(data["entries"]))
