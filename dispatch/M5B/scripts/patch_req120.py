"""补 REQ-120 对 #10 的回指（合并后两个锚点都要有 source_refs）。"""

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
    target = next(req for req in data["requirements"] if req["req_id"] == "REQ-120")
    anchor = "codist/2026-11-09-review-reqs#10"
    if anchor not in target["source_refs"]:
        target["source_refs"].append(anchor)
    PATH.write_text(
        text[:start] + "\n" + json.dumps(data, ensure_ascii=False, indent=2) + text[end:],
        encoding="utf-8",
    )
    print("REQ-120 source_refs", target["source_refs"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
