"""把 dry-run.md 的对象行指到当前 revision 与 hash 前 8 位。"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")


def main() -> int:
    doc = (ROOT / "drawings" / "DRW-0023.md").read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", doc, re.S).group(1))
    rev = block["revision"]
    h8 = block["confirmation"]["drawing_hash"][:8]
    p = ROOT / "dispatch" / "DRW-0023" / "dry-run.md"
    t = p.read_text(encoding="utf-8")
    t = re.sub(r"> 对象：`drawings/DRW-0023\.md`[^\n]*\n",
               f"> 对象：`drawings/DRW-0023.md` **rev{rev}** 候选稿，`drawing_hash = {h8}…`"
               "（以机器块 `confirmation` 为准；rev1/rev2 的干跑记录见 git 历史）；\n", t, count=1)
    p.write_text(t, encoding="utf-8", newline="\n")
    print(f"dry-run.md -> rev{rev} {h8}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
