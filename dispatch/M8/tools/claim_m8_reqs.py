"""Claim the M8 REQs on their owning components in ARCH rev29."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
DOC = ROOT / "arch" / "ARCH-0001.md"

CLAIMS = {
    "review": ["REQ-12", "REQ-13", "REQ-14", "REQ-16", "REQ-17", "REQ-158", "REQ-159"],
    "worker-runtime": ["REQ-160", "REQ-161", "REQ-162", "REQ-163"],
    "ledger": ["REQ-164", "REQ-169"],
    "plan": ["REQ-165"],
    "tooling": ["REQ-166"],
    "agent-channels": ["REQ-167", "REQ-168"],
}


def main() -> int:
    text = DOC.read_text(encoding="utf-8")
    m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    block = json.loads(m.group(1))
    changed: list[str] = []
    for comp in block["components"]:
        cid = comp.get("id")
        if cid not in CLAIMS:
            continue
        refs = comp.setdefault("req_refs", [])
        for req in CLAIMS[cid]:
            if req not in refs:
                refs.append(req)
                changed.append(f"{cid}+{req}")
        comp["req_refs"] = refs
    if not changed:
        print("nothing to do")
        return 0
    dumped = json.dumps(block, ensure_ascii=False, indent=2)
    new_text = text[: m.start(1)] + dumped + text[m.end(1):]
    DOC.write_text(new_text, encoding="utf-8")
    print(f"claimed {len(changed)}: {' '.join(changed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
