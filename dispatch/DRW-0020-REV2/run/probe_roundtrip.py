"""Inspect whether the drawing JSON block round-trips through json.dumps exactly."""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys

sys.path.insert(0, "src")
from codist import declarations  # noqa: E402

for name in ("DRW-0020", "DRW-0021"):
    path = pathlib.Path("drawings") / f"{name}.md"
    text = path.read_text(encoding="utf-8")
    match = re.search(r"```codist-drawing\n(.*?)\n```", text, re.S)
    assert match is not None
    raw = match.group(1)
    data = json.loads(raw)
    rendered = json.dumps(data, ensure_ascii=False, indent=2)
    print(name, "equal=", rendered == raw, "len", len(raw), len(rendered))
    if rendered != raw:
        for index, (left, right) in enumerate(zip(raw, rendered)):
            if left != right:
                print("first diff at", index)
                print("raw     ", repr(raw[max(0, index - 60):index + 60]))
                print("rendered", repr(rendered[max(0, index - 60):index + 60]))
                break
    print(" drawing_hash", declarations.drawing_hash(data))
    print(" file sha", hashlib.sha256(path.read_bytes()).hexdigest(), "bytes", path.stat().st_size)
