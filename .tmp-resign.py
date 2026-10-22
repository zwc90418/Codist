"""一次性：把 PRD 退回 rev1 并重签（清场后重跑）。"""

import copy
import json
import shutil
from pathlib import Path

from codist.canonical import prd_digest
from codist.ledger import utc_now_ms

path = Path("prd/PRD-0001.md")
text = path.read_text(encoding="utf-8")
fence = "`" * 3
head, rest = text.split(fence + "codist-prd\n", 1)
block_text, tail = rest.split(fence, 1)
block = json.loads(block_text)

block["revision"] = 1
block["confirmation"] = {
    "by": "operator",
    "at": utc_now_ms(),
    "digest": prd_digest(block["requirements"], block["acceptance"]),
    "projection": {
        "requirements": copy.deepcopy(block["requirements"]),
        "acceptance": copy.deepcopy(block["acceptance"]),
    },
}

path.write_text(
    head + fence + "codist-prd\n" + json.dumps(block, ensure_ascii=False, indent=2) + "\n" + fence + tail,
    encoding="utf-8",
    newline="\n",
)

for target in ("prd/REGISTRY.json", "ledger", "drawings"):
    item = Path(target)
    if item.is_dir():
        shutil.rmtree(item)
    elif item.exists():
        item.unlink()
for stale in Path("prd").glob("*.rev*.json"):
    stale.unlink()

print("rev", block["revision"], "digest", block["confirmation"]["digest"])
