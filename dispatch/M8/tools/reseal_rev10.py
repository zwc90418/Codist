"""rev10 候选块：确认块重绑（drawing_hash 随机器块变化重算）。"""

import json
import pathlib
from datetime import datetime, timedelta, timezone

from codist.declarations import drawing_hash

path = pathlib.Path("dispatch/M8/M8A/drawing-block.json")
block = json.loads(path.read_text(encoding="utf-8"))
digest = drawing_hash(block)
confirmation = block["confirmation"]
confirmation["drawing_hash"] = digest
confirmation["at"] = datetime.now(timezone(timedelta(hours=8))).replace(microsecond=0).isoformat()
confirmation["by"] = "supervisor"
confirmation["capability_ref"] = "operator@2026-11-23T01:45+08:00:M8 夜间授权全链代签"
path.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("drawing_hash:", digest)
print("confirmation:", json.dumps(confirmation, ensure_ascii=False))
