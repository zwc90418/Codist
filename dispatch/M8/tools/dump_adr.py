"""Dump the last ADR, the technology list and the migrations list from ARCH rev28."""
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
    parts = ["== ADR last two =="]
    for adr in block["adrs"][-2:]:
        parts.append(json.dumps(adr, ensure_ascii=False, indent=1))
    parts.append("\n== technology ids ==")
    parts.append(json.dumps([t.get("point") for t in block["technology"]], ensure_ascii=False))
    parts.append("\n== build_buy ids ==")
    parts.append(json.dumps([{"id": b.get("id"), "decision": b.get("decision")} for b in block["build_buy"]], ensure_ascii=False))
    parts.append("\n== migrations ==")
    parts.append(json.dumps(block["migrations"], ensure_ascii=False, indent=1)[:1500])
    parts.append("\n== confirmation ==")
    parts.append(json.dumps(block["confirmation"], ensure_ascii=False, indent=1))
    parts.append("\n== arch_head ==")
    parts.append(json.dumps({k: block[k] for k in ("schema", "arch_id", "revision", "title", "mode")}, ensure_ascii=False, indent=1))
    (OUT / "adr.txt").write_text("\n".join(parts), encoding="utf-8")
    print("ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
