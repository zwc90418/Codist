"""把某条 impact 记录的 affected 加宽到它自己 diff 反推的候选集（幂等）。"""

import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from codist import arch_impact  # noqa: E402

path = Path(sys.argv[1])
record = json.loads(path.read_text(encoding="utf-8"))
cand = arch_impact.candidate_set(record["evidence"]["diff"])
affected = record["affected"]
before = {k: len(affected.get(k, [])) for k in ("components", "modules", "drawings", "milestones")}
for key, values in cand.items():
    affected[key] = sorted(set(affected.get(key, [])) | set(values))
affected["milestones"] = sorted(set(affected["milestones"]) | {"M9"})
after = {k: len(affected.get(k, [])) for k in ("components", "modules", "drawings", "milestones")}
path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("before", before)
print("after ", after)
print("findings:", arch_impact.validate_against_record(record))
