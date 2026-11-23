"""List distinct evidence paths in ARCH current_state (UTF-8 out)."""
from __future__ import annotations

import collections
import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "tools" / "out"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1))
    counter: collections.Counter[str] = collections.Counter()
    sample: dict[str, dict] = {}
    for row in block["current_state"]:
        for ev in row.get("evidence") or []:
            path = ev.get("path")
            counter[path] += 1
            sample.setdefault(path, ev)
    lines = [f"claims: {len(block['current_state'])}"]
    for path, n in counter.most_common():
        lines.append(f"{n:3}  {path}   {json.dumps(sample[path], ensure_ascii=False)[:160]}")
    (OUT / "evidence.txt").write_text("\n".join(lines), encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
