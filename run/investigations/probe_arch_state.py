import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
block = json.loads(re.search(r"```codist-arch\n(.*?)\n```",
                            (ROOT / "arch/ARCH-0001.md").read_text(encoding="utf-8"), re.S).group(1))
for key in ("current_state", "target_state"):
    rows = block.get(key) or []
    hits = [row for row in rows if "preview" in json.dumps(row, ensure_ascii=False)]
    print(key, "len:", len(rows), "preview hits:", json.dumps(hits, ensure_ascii=False)[:300])
    if rows:
        print("   sample:", json.dumps(rows[:2], ensure_ascii=False)[:200])
