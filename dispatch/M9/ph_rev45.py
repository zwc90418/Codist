import json
from datetime import datetime
from pathlib import Path

from codist import review_placeholder
from codist.canonical import prd_hash

raw = Path("prd/PRD-0001.md").read_text(encoding="utf-8")
FENCE = "```codist-prd\n"
s = raw.index(FENCE) + len(FENCE)
e = raw.index("\n```", s)
block = json.loads(raw[s:e])
assert block["revision"] == 45
digest = prd_hash(block)
ph = review_placeholder.make_placeholder(
    "prd", "PRD-0001", 45, digest,
    reason="M9 形态修复（rev45 只补版本记录行）的独立评审待跑",
    target_milestone="M9",
    created_by="supervisor",
    at=datetime.now().astimezone().isoformat(timespec="seconds"),
)
Path("reviews/PRD-0001.rev45.placeholder.json").write_text(
    json.dumps(ph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("hash", digest, "placeholder ok")
