import json
import sys
from datetime import datetime
from pathlib import Path

from codist import drawing_schema, review_placeholder

path = Path(sys.argv[1])
raw = path.read_text(encoding="utf-8")
fence = "```codist-drawing\n"
start = raw.index(fence) + len(fence)
end = raw.index("\n```", start)
block = json.loads(raw[start:end])
drawing_id = block["drawing_id"]
revision = block["revision"]
digest = drawing_schema.drawing_hash({k: v for k, v in block.items() if k != "confirmation"})
ph = review_placeholder.make_placeholder(
    "drawing", drawing_id, revision, digest,
    reason="M9 收口修复（REQ-182/AC-208）：评审桥图纸 rev1 的独立评审待跑（先注册以派工，收口前补 @2 记录）",
    target_milestone="M9",
    created_by="supervisor",
    at=datetime.now().astimezone().isoformat(timespec="seconds"),
)
out = Path("reviews") / f"{drawing_id}.rev{revision}.placeholder.json"
if out.exists():
    print("exists", out, json.loads(out.read_text(encoding="utf-8"))["artifact"]["hash"], "vs", digest)
else:
    out.write_text(json.dumps(ph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("wrote", out, digest)
