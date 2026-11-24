"""Compute the drawing placeholder hash mode for DRW-0025 (read-only)."""

import io
import json
import sys

sys.path.insert(0, "src")
sys.stdout.reconfigure(encoding="utf-8")

from codist import drawing_schema, review_placeholder  # noqa: E402

FENCE = "`" * 3 + "codist-drawing"
text = io.open("drawings/DRW-0025.md", encoding="utf-8").read()
start = text.index(FENCE) + len(FENCE)
block = json.loads(text[start:text.index("`" * 3, start)])
print("drawing_hash(block)        =", drawing_schema.drawing_hash(block))
try:
    print("artifact_hash('drawing')   =", review_placeholder.artifact_hash("drawing", block))
except Exception as exc:  # noqa: BLE001
    print("artifact_hash raised:", exc)
