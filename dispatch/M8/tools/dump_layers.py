"""Dump ARCH layers + third target_state entry + per-component module lists."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "tools" / "out"


def arch_block() -> dict:
    text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    return json.loads(re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    block = arch_block()
    parts = ["== layers ==", json.dumps(block["layers"], ensure_ascii=False, indent=1)]
    parts.append("\n== target_state all ==")
    for row in block["target_state"]:
        parts.append(json.dumps(row, ensure_ascii=False, indent=1))
    parts.append("\n== components ==")
    for comp in block["components"]:
        mods = [m["id"] for m in block["modules"] if m.get("component") == comp.get("id")]
        parts.append(f"{comp.get('id')}: {mods}")
    (OUT / "layers.txt").write_text("\n".join(parts), encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
