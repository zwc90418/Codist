"""把 dry-run.md 的 rev3 段重置成只带当前 drawing_hash 的 stub（重建副本前用）。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from codist.drawing import read_document  # noqa: E402
from codist.drawing_schema import drawing_hash  # noqa: E402


def main() -> int:
    path = ROOT / "dispatch" / "DRW-0015" / "dry-run.md"
    block, _ = read_document(ROOT / "drawings" / "DRW-0015.md")
    digest = drawing_hash(block)
    text = path.read_text(encoding="utf-8")
    head = text.split("## rev3 干跑", 1)[0]
    stub = (
        "## rev3 干跑\n\n"
        f"- 本稿 `revision 3` / `codist/drawing@7`；`drawing_hash` 前 8 位 "
        f"`{digest[:8]}`（完整值见 `receipt.md` 与评审记录）。\n"
    )
    path.write_bytes((head + stub).encode("utf-8"))
    print("stub hash", digest[:8])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
