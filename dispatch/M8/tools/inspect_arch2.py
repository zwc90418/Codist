"""Print ARCH rev28 module/target_state shapes plus PRD rev37 pin hash."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")


def arch_block() -> dict:
    text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")
    return json.loads(re.search(r"```codist-arch\n(.*?)\n```", text, re.S).group(1))


def main() -> int:
    reg = json.loads((ROOT / "prd" / "REGISTRY.json").read_text(encoding="utf-8"))
    print("== PRD registry ==")
    print(json.dumps(reg, ensure_ascii=False)[:600])

    block = arch_block()
    mods = block["modules"]
    print("\n== module objects sample ==")
    for mod in mods[:3]:
        print(json.dumps(mod, ensure_ascii=False))
    from collections import Counter

    print("status counts:", Counter(m.get("status") for m in mods))
    print("components:", [c.get("id") for c in block.get("components") or []])
    print("planned modules:", [m["id"] for m in mods if m.get("status") != "existing"])

    print("\n== target_state sample ==")
    ts = block["target_state"]
    print(json.dumps(ts[:2], ensure_ascii=False, indent=1)[:1200])
    print("target_state len:", len(ts))
    print("technology:", len(block.get("technology") or []))
    print("build_buy:", len(block.get("build_buy") or []))
    print("adrs:", [a.get("id") for a in block.get("adrs") or []])
    print("gaps:", [g.get("id") for g in block.get("gaps") or []])
    print("migrations:", len(block.get("migrations") or []))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
