"""为 DRW-0043 rev2 落占位评审记录（review_placeholder 是唯一写入口）。"""

import json
from datetime import datetime
from pathlib import Path

from codist import drawing_schema, review_placeholder

drawing_id, rev = "DRW-0043", 2
raw = Path(f"drawings/{drawing_id}.md").read_text(encoding="utf-8")
fence = "```" + "codist-drawing"
start = raw.index(fence) + len(fence)
end = raw.index("```", start)
block = json.loads(raw[start:end])
block.pop("confirmation", None)
digest = drawing_schema.drawing_hash(block)
at = datetime.now().astimezone().isoformat(timespec="seconds")
path = Path("reviews") / f"{drawing_id}.rev{rev}.placeholder.json"
data = review_placeholder.make_placeholder(
    "drawing", drawing_id, rev, digest,
    reason=f"M9 收口 P2 修复（REQ-169/174/175）：T01 评审/债务/透镜 8 条，T02 预览 3 条。占位文件 {path.as_posix()}。",
    target_milestone="M9",
    created_by="supervisor",
    at=at,
)
path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("wrote", path, digest)
