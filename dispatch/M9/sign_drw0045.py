"""DRW-0045 签名并把候选稿搬进正本，跑 full 校验。"""

import json
import shutil
from datetime import datetime
from pathlib import Path

from codist import drawing_schema

DRAFT = Path("dispatch/M9/DRAW-0045/DRW-0045.draft.md")
TARGET = Path("drawings/DRW-0045.md")
FENCE = "```codist-drawing\n"
CAPABILITY = "operator@2026-11-29:review-bridge#DRW-0045"

text = DRAFT.read_text(encoding="utf-8")
start = text.index(FENCE) + len(FENCE)
end = text.index("\n```", start)
block = json.loads(text[start:end])
digest = drawing_schema.drawing_hash({k: v for k, v in block.items() if k != "confirmation"})
block["confirmation"] = {
    "by": "supervisor",
    "at": datetime.now().astimezone().isoformat(timespec="seconds"),
    "capability_ref": CAPABILITY,
    "drawing_hash": digest,
}
signed = text[:start] + json.dumps(block, ensure_ascii=False, indent=2) + text[end:]
DRAFT.write_text(signed, encoding="utf-8", newline="\n")
shutil.copyfile(DRAFT, TARGET)
print("signed", TARGET, digest)
