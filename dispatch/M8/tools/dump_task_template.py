"""把 DRW-0022 T01 的 expected / deliverables / declarations / steps 原样打印，作为 M8a 的写法母本。"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "M8A"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    text = (ROOT / "drawings" / "DRW-0022.md").read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
    task = block["tasks"][0]
    parts = ["== steps ==", json.dumps(task["steps"], ensure_ascii=False, indent=1)]
    parts.append("\n== expected ==")
    parts.append(json.dumps(task["expected"], ensure_ascii=False, indent=1))
    parts.append("\n== deliverables (first 4) ==")
    parts.append(json.dumps(task["deliverables"][:4], ensure_ascii=False, indent=1))
    parts.append("\n== declarations ==")
    parts.append(json.dumps(task["declarations"], ensure_ascii=False, indent=1))
    parts.append("\n== done_when ==")
    parts.append(json.dumps(task["done_when"], ensure_ascii=False, indent=1))
    (OUT / "template-task.txt").write_text("\n".join(parts), encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
