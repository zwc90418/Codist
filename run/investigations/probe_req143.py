import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
t = (ROOT / "prd/PRD-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-prd\r?\n(.*?)\r?\n```", t, re.S).group(1))
for rid in ("REQ-143", "REQ-144"):
    req = next(item for item in block["requirements"] if item["req_id"] == rid)
    print(rid, ":", req["statement"])
    print()
