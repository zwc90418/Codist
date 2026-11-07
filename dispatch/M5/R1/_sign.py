"""Supervisor-only: re-sign PRD confirmation (recompute digest + projection).

Mirrors what `codist prd confirm` (REQ-105) will do; used until that command exists.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, "src")

from codist.prd_checks import prd_digest  # noqa: E402

FENCE = "```codist-prd"
AT = "2026-11-07T14:40:00+08:00"


def main() -> int:
    path = Path("prd/PRD-0001.md")
    text = path.read_text(encoding="utf-8")
    start = text.index(FENCE) + len(FENCE)
    end = text.index("```", start)
    block = json.loads(text[start:end])
    digest = prd_digest(block["requirements"], block["acceptance"])
    block["confirmation"] = {
        "by": "operator",
        "at": AT,
        "digest": digest,
        "projection": {
            "requirements": block["requirements"],
            "acceptance": block["acceptance"],
        },
    }
    rendered = "\n" + json.dumps(block, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text[:start] + rendered + text[end:], encoding="utf-8")
    print("digest", digest)
    print("revision", block["revision"], "reqs", len(block["requirements"]), "acs", len(block["acceptance"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
