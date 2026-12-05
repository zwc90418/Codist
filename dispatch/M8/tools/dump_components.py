"""Print full component objects from ARCH rev29 (UTF-8 out)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "tools" / "out"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1))
    lines = [f"components: {len(block['components'])}"]
    for comp in block["components"]:
        keys = sorted(comp.keys())
        lines.append(f"\n{comp.get('id')}  keys={keys}")
        lines.append(json.dumps({k: v for k, v in comp.items() if k != 'modules'}, ensure_ascii=False, indent=1)[:700])
        if "modules" in comp:
            lines.append(f"  modules n={len(comp['modules'])}")
    (OUT / "components.txt").write_text("\n".join(lines), encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
