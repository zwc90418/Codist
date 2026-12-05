"""把 rev29 的 confirmation 摘掉，再用 operator + 显式授权重签（工具的首签路径）。

背景：`prd confirm` 在摘要相同时幂等返回，不会改写签名者；要换签字人只能先移除旧块，
再用首签写一条 operator 签名。内容（requirements/acceptance）不动。
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PATH = ROOT / "prd" / "PRD-0001.md"
MARKER = "```codist-prd"
CLOSE = "\n```"


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    start = text.index(MARKER) + len(MARKER)
    end = text.index(CLOSE, start)
    data = json.loads(text[start:end])
    assert data["revision"] == 29
    data.pop("confirmation", None)
    PATH.write_text(
        text[:start] + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + text[end:],
        encoding="utf-8",
    )
    print("confirmation removed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
