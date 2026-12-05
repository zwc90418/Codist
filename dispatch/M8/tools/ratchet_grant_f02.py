"""给 drawing.py 加棘轮批准（REPAIR-01 F02 必增行；到期日 = M8 收口批）。"""

import json
from pathlib import Path

path = Path("arch/ratchet.json")
data = json.loads(path.read_text(encoding="utf-8"))
key = "src/codist/drawing.py"
row = data[key]
row["approval"] = {
    "by": "supervisor",
    "at": "2026-11-24T00:30+08:00",
    "capability_ref": "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签#ratchet-growth",
    "lines": 1560,
}
path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                encoding="utf-8", newline="\n")
print(key, data[key])
