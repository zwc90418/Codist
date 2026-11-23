"""Check whether the ARCH machine block round-trips through json.dumps(indent=2)."""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "tools" / "out"
DOC = ROOT / "arch" / "ARCH-0001.md"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    text = DOC.read_text(encoding="utf-8")
    m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    raw = m.group(1)
    block = json.loads(raw)
    dumped = json.dumps(block, ensure_ascii=False, indent=2)
    same = dumped == raw
    lines = [f"round-trip identical: {same}", f"raw chars={len(raw)} dumped chars={len(dumped)}"]
    if not same:
        diff = list(difflib.unified_diff(raw.splitlines(), dumped.splitlines(),
                                         fromfile="raw", tofile="dumped", lineterm="", n=2))
        lines.append(f"diff lines={len(diff)}")
        lines.extend(diff[:80])
    (OUT / "roundtrip.txt").write_text("\n".join(lines), encoding="utf-8")
    print("identical" if same else "different")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
