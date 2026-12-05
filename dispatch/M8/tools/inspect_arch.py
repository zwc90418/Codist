"""Dump the machine block shape of arch/ARCH-0001.md so rev29 can be edited surgically."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(r"F:\codist")
DOC = ROOT / "arch" / "ARCH-0001.md"


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    if not m:
        print("NO JSON BLOCK")
        return 1
    block = json.loads(m.group(1))
    print("schema     :", block.get("schema"))
    print("id         :", block.get("id"))
    print("revision   :", block.get("revision"))
    print("title      :", block.get("title"))
    print("top keys   :", sorted(block.keys()))
    for k in ("prd", "pins", "status", "confirmed", "confirmation"):
        if k in block:
            print(f"{k:11}:", json.dumps(block[k], ensure_ascii=False)[:400])
    layers = block.get("layers") or []
    print(f"layers ({len(layers)}):")
    for lay in layers:
        if isinstance(lay, dict):
            print("   -", lay.get("id"), "|", lay.get("name"), "|", str(lay.get("rule") or "")[:80])
        else:
            print("   -", lay)
    mods = block.get("modules") or []
    print(f"modules ({len(mods)}):")
    for mod in mods:
        print(
            "   -",
            mod.get("id"),
            "| layer=", mod.get("layer"),
            "| pkg=", mod.get("package"),
            "| files=", len(mod.get("files") or []),
            "| gates=", mod.get("gates"),
        )
    for key in ("gates", "drivers", "seams", "decisions", "debt", "layers_allowlist"):
        if key in block:
            v = block[key]
            print(f"{key}: {type(v).__name__} len={len(v) if hasattr(v, '__len__') else '-'}")
            if isinstance(v, dict):
                print("   keys:", list(v.keys())[:20])
            elif isinstance(v, list) and v:
                print("   first:", json.dumps(v[0], ensure_ascii=False)[:300])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
