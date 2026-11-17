"""写图纸 confirmation：重算 drawing_hash，按本轮 A①-6 的授权填写。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from codist.drawing_schema import drawing_hash  # noqa: E402

CAPABILITY = "operator@2026-11-17T19:30+08:00:A1-continue-DRW-0003#milestone-override"


def main(argv: list[str]) -> int:
    path, at = Path(argv[0]), argv[1]
    text = path.read_bytes().decode("utf-8")
    marker = "```codist-drawing\n"
    head, rest = text.split(marker, 1)
    body, tail = rest.split("\n```", 1)
    block = json.loads(body)
    digest = drawing_hash(block)
    block["confirmation"] = {
        "by": "supervisor",
        "at": at,
        "capability_ref": CAPABILITY,
        "drawing_hash": digest,
    }
    path.write_bytes(
        (head + marker + json.dumps(block, ensure_ascii=False, indent=2) + "\n```" + tail).encode("utf-8")
    )
    print(digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
