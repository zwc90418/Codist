"""协议前置：把 ARCH 机器块的 revision 从 --from 顶到 --to（只动 revision 一个字段）。"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

REV_TO = int(sys.argv[1])
PATH = Path(r"F:\codist\arch\ARCH-0001.md")
text = PATH.read_text(encoding="utf-8")
m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
block = json.loads(m.group(1))
if block["revision"] + 1 != REV_TO:
    sys.exit(f"expected bump from {block['revision']} to {REV_TO}")
block["revision"] = REV_TO
text = text[: m.start(1)] + json.dumps(block, ensure_ascii=False, indent=2) + text[m.end(1) :]
PATH.write_text(text, encoding="utf-8", newline="\n")
print("revision bumped to", REV_TO)
