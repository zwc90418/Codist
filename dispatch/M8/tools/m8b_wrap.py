"""把 block json 重新包进 drawings/DRW-0024.md 的机器块（散文原样保留）。"""

import json
import pathlib

doc = pathlib.Path("drawings/DRW-0024.md")
block = json.loads(pathlib.Path("dispatch/M8/M8B/drawing-block.json").read_text(encoding="utf-8"))
text = doc.read_text(encoding="utf-8")
start = text.index("```codist-drawing\n") + len("```codist-drawing\n")
end = text.index("\n```", start)
new = json.dumps(block, ensure_ascii=False, indent=2)
doc.write_text(text[:start] + new + text[end:], encoding="utf-8", newline="\n")
print("rewrapped; block bytes", len(new.encode("utf-8")))
