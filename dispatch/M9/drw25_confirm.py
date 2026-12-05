"""给 DRW-0025 机器块插入 confirmation（文本插入，保持其余字节不变），并复核 drawing_hash 不变。"""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from codist import drawing_schema  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
PATH = ROOT / "drawings" / "DRW-0025.md"
FENCE = "`" * 3 + "codist-drawing"
EXPECTED_HASH = "bfc7db209fc36478d7e8e136bdd4e8b0029a6bc5687476da0d23b45e02897c3e"

ANCHOR = '  "milestone": "M9",\n'
CONFIRM = (
    '  "confirmation": {\n'
    '    "by": "supervisor",\n'
    '    "at": "2026-11-25T07:10:00+08:00",\n'
    '    "capability_ref": "operator@2026-11-25:supervisor-handover#DRW-0025-rev1",\n'
    f'    "drawing_hash": "{EXPECTED_HASH}"\n'
    '  },\n'
)


def main() -> int:
    text = PATH.read_text(encoding="utf-8")
    start = text.index(FENCE) + len(FENCE)
    end = text.index("`" * 3, start)
    before = json.loads(text[start:end])
    assert "confirmation" not in before, "已有一条 confirmation"
    assert drawing_schema.drawing_hash(before) == EXPECTED_HASH, drawing_schema.drawing_hash(before)
    assert text.count(ANCHOR) == 1, text.count(ANCHOR)
    text = text.replace(ANCHOR, ANCHOR + CONFIRM, 1)
    PATH.write_text(text, encoding="utf-8", newline="\n")

    start = text.index(FENCE) + len(FENCE)
    after = json.loads(text[start:text.index("`" * 3, start)])
    print("confirmation:", json.dumps(after["confirmation"], ensure_ascii=False))
    print("drawing_hash after insert:", drawing_schema.drawing_hash(after))
    assert drawing_schema.drawing_hash(after) == EXPECTED_HASH, "插入 confirmation 改变了 drawing_hash"
    print("crlf:", text.count("\r\n"), "chars:", len(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
