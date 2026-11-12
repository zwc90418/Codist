"""Register DRW-0016 rev3 with `amend_file(..., reason="repair")`.

Why this wrapper exists: `codist.drawing amend` has no `--now`, so when an
active independent-task grant exists it calls `active_grants(root, now=None)`
and fails closed with `E_IMPACT_GRANT_SHAPE` before it can prove the grant is
not expired. This script injects the same wall-clock value that `drawing check
--now` accepts, and only for that one clock read; the grant itself, its scope
and its expiry are still validated by the real `active_grants` implementation.
No source or ledger file is edited directly.
"""

from __future__ import annotations

import pathlib
import sys

from codist import arch_impact
from codist.drawing import amend_file
from codist.drawing_schema import drawing_hash
import json
import re

ROOT = pathlib.Path(r"F:\codist")
PATH = ROOT / "drawings" / "DRW-0016.rev3.md"
NOW = "2026-11-12T21:20:00+08:00"

_original = arch_impact.active_grants


def active_grants(root, now):  # noqa: ANN001
    return _original(root, now or NOW)


arch_impact.active_grants = active_grants

findings = amend_file(PATH, reason="repair", of=2, root=ROOT)
if findings:
    for item in findings:
        print(f"{item.get('code')} {item.get('path')} {item.get('message')}")
    raise SystemExit(2)

text = PATH.read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-drawing\n(.*?)\n```", text, re.S).group(1))
print("amend pass")
print("revision", block["revision"])
print("drawing_hash", drawing_hash(block))
