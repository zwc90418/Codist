import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))

from codist import supervisor_preview as sp  # noqa: E402

text = Path("run/investigations/guidance_0028_t02_r4.md").read_text(encoding="utf-8")
RAW = sp._RAW_SPLIT
TOK = sp._TOK_SPLIT
lines = text.splitlines()
split = next((i for i, l in enumerate(lines) if l.strip() == sp.READONLY_SECTION), len(lines))
block, _ = __import__("codist.drawing_registry", fromlist=["x"]).load_registered(Path("."), "DRW-0028", 7, None) if False else (None, None)
for idx, line in enumerate(lines[:split], 1):
    for chunk in TOK.split(line):
        if not chunk:
            continue
        for tok in sp._split_non_drive_colons(chunk):
            trimmed = sp._trim_tok(tok)
            if trimmed == "/" or (trimmed and trimmed.startswith("/")):
                print("line", idx, "chunk", repr(chunk), "token", repr(trimmed))
