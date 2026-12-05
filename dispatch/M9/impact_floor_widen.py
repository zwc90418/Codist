"""把最新一条 impact 记录的 affected 加宽到 `codist.impact` 门的 PRD 候选集（幂等）。

门用的是 `impact._candidates_for_current(root)`（PRD head 与上一已注册版的 diff + 已注册图纸 scope + ARCH 组件表），
不是记录自带的 ARCH diff。本脚本只加宽、不删；加宽后自检 `floor_findings` 应为空。
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from codist import impact, impact_prd  # noqa: E402

RECORD = Path(sys.argv[1])
record = json.loads(RECORD.read_text(encoding="utf-8"))
doc = impact._candidates_for_current(Path("."))
floor = impact_prd.affected_floor(doc)
affected = record["affected"]
before = {k: len(affected.get(k, [])) for k in ("components", "modules", "drawings")}
for key in ("components", "modules", "drawings"):
    affected[key] = sorted(set(affected.get(key, [])) | set(floor.get(key) or []))
affected["milestones"] = sorted(set(affected.get("milestones", [])) | {"M9"})
after = {k: len(affected.get(k, [])) for k in ("components", "modules", "drawings")}
RECORD.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("floor:", {k: floor.get(k) for k in ("components", "modules", "drawings")})
print("before", before, "after", after)
print("missing now:", impact_prd.floor_findings(record, floor))
