"""从 0b76a89d 的 rev4 稿回推 b1fa9d58（已注册的 rev4）：去掉 W-08、属主改回 _publish_wake、at 回到 12:06:16。"""

import json
import re
import sys
from pathlib import Path

root = Path(r"F:\codist")
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402

src = root / "dispatch/M9/DRAW-0047-rev4/DRW-0047.rev4.draft.md"
text = src.read_text(encoding="utf-8")
m = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
block = json.loads(m.group(1))
print("current hash", block["confirmation"]["drawing_hash"])

block["architecture"]["wiring"] = [w for w in block["architecture"]["wiring"] if w["id"] != "W-08"]
t04 = next(t for t in block["tasks"] if t["task_id"] == "T04")
t04["declarations"]["authority_of"] = ["supervisor#_publish_wake"]
block["confirmation"]["at"] = "2026-11-29T12:06:16+08:00"
block["confirmation"]["drawing_hash"] = ""
block["confirmation"]["drawing_hash"] = drawing_hash(block)

body = json.dumps(block, ensure_ascii=False, indent=2)
out = root / "dispatch/M9/DRAW-0047-rev4/DRW-0047.rev4.exact.md"
out.write_text(text[: m.start(1)] + body + text[m.end(1):], encoding="utf-8", newline="\n")
print("rebuilt hash", block["confirmation"]["drawing_hash"])
print("target      b1fa9d58bb5792fdba04f7f0b87754e6209448ac49e358403eacf301676008b6")
print("match:", block["confirmation"]["drawing_hash"] == "b1fa9d58bb5792fdba04f7f0b87754e6209448ac49e358403eacf301676008b6")
