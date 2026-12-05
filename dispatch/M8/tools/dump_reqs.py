"""Dump M8 REQ statements + ACs (UTF-8 file, avoids console codepage mangling)."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"F:\codist")
OUT = ROOT / "dispatch" / "M8" / "tools" / "out"

IDS = ["REQ-12", "REQ-13", "REQ-14", "REQ-16", "REQ-17"] + [f"REQ-{n}" for n in range(158, 170)]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    text = (ROOT / "prd" / "PRD-0001.md").read_text(encoding="utf-8")
    block = json.loads(re.search(r"```codist-prd\n(.*?)\n```", text, re.S).group(1))
    reqs = {r["req_id"]: r for r in block["requirements"]}
    acs = {a["ac_id"]: a for a in block["acceptance"]}
    lines: list[str] = []
    for rid in IDS:
        req = reqs.get(rid)
        if req is None:
            lines.append(f"### {rid} MISSING")
            continue
        lines.append(f"### {rid}  origin={req.get('origin')}")
        lines.append(f"statement: {req.get('statement')}")
        lines.append(f"source_refs: {req.get('source_refs')}")
        for aid in req.get("acceptance") or []:
            ac = acs.get(aid, {})
            lines.append(f"  - {aid}: {ac.get('criterion')}")
            verify = ac.get("verify") or {}
            lines.append(f"      verify: {json.dumps(verify, ensure_ascii=False)[:300]}")
        lines.append("")
    target = OUT / "m8-reqs.txt"
    target.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
