"""把候选图纸 EP-03 的 ref.revision 改成给定值（只用于试跑，不碰真图纸）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from codist.drawing import read_document  # noqa: E402


def main(argv: list[str]) -> int:
    path, revision = Path(argv[0]), int(argv[1])
    text = path.read_bytes().decode("utf-8")
    marker = "```codist-drawing\n"
    head, rest = text.split(marker, 1)
    body, tail = rest.split("\n```", 1)
    block = json.loads(body)
    for entry in block["architecture"]["entrypoints"]:
        if entry.get("id") == "EP-03":
            entry["ref"]["revision"] = revision
    path.write_bytes(
        (head + marker + json.dumps(block, ensure_ascii=False, indent=2) + "\n```" + tail).encode("utf-8")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
