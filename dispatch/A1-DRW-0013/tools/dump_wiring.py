"""只读：打印一张图纸的 wiring negative 摘要。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "drawings" / "DRW-0013.md"
    text = path.read_text(encoding="utf-8")
    marker = "```codist-drawing\n"
    start = text.index(marker) + len(marker)
    end = text.index("\n```", start)
    block = json.loads(text[start:end])
    for edge in block["architecture"]["wiring"]:
        negative = edge.get("negative") or {}
        print(
            edge["id"], "|", edge["to"], "|", negative.get("expect_exit"), "|",
            negative.get("error_code"), "|", (negative.get("cmd") or "")[:130],
        )


if __name__ == "__main__":
    main()
