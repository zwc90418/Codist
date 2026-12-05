"""Supervisor-only: build PRD rev21 = rev20 minus the six AC rewrites.

rev20 registered the six tightened ACs, which invalidated four closed drawings
(their scopes contain AC-08/48/69/70/81/111 and REQ-62/92).  Those drawings
cannot prove the tightened criteria, so rev21 restores the original AC text and
the original source_refs, and keeps everything else rev20 added.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "src")

FENCE = "```codist-prd"
REVERT_ACS = ("AC-08", "AC-48", "AC-69", "AC-70", "AC-81", "AC-111")
REVERT_REQS = ("REQ-62", "REQ-92")


def head_block() -> dict:
    text = subprocess.run(
        ["git", "show", "HEAD:prd/PRD-0001.md"],
        capture_output=True, text=True, encoding="utf-8", check=True,
    ).stdout
    start = text.index(FENCE) + len(FENCE)
    return json.loads(text[start:text.index("```", start)])


def main() -> int:
    path = Path("prd/PRD-0001.md")
    text = path.read_text(encoding="utf-8")
    start = text.index(FENCE) + len(FENCE)
    end = text.index("```", start)
    block = json.loads(text[start:end])
    old = head_block()

    old_ac = {item["ac_id"]: item for item in old["acceptance"]}
    old_req = {item["req_id"]: item for item in old["requirements"]}
    changed: list[str] = []
    for item in block["acceptance"]:
        if item["ac_id"] in REVERT_ACS:
            item["criterion"] = old_ac[item["ac_id"]]["criterion"]
            item["verify"] = old_ac[item["ac_id"]]["verify"]
            changed.append(item["ac_id"])
    for item in block["requirements"]:
        if item["req_id"] in REVERT_REQS:
            item["source_refs"] = old_req[item["req_id"]]["source_refs"]
            changed.append(item["req_id"])

    missing = [name for name in REVERT_ACS + REVERT_REQS if name not in changed]
    if missing:
        print("missing", missing)
        return 1
    block["revision"] = 21
    path.write_text(
        text[:start] + "\n" + json.dumps(block, indent=2, ensure_ascii=False) + "\n" + text[end:],
        encoding="utf-8", newline="\n",
    )
    print("reverted", changed, "revision", block["revision"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
