"""把 MILESTONES.draft 的 arch pin 升到 rev16。"""

from __future__ import annotations

import json
import pathlib
import re

from codist.arch_schema import content_digest

arch_text = pathlib.Path(r"F:\codist\arch\ARCH-0001.md").read_text(encoding="utf-8")
block = json.loads(re.search(r"```codist-arch\n(.*?)\n```", arch_text, re.S).group(1))
digest = content_digest(block)
print("arch rev", block["revision"], "hash", digest)

path = pathlib.Path(r"F:\codist\docs\MILESTONES.draft.md")
text = path.read_text(encoding="utf-8")
match = re.search(r"```codist-milestones\n(.*?)\n```", text, re.S)
plan = json.loads(match.group(1))
plan["arch"] = {"id": "ARCH-0001", "rev": block["revision"], "hash": digest}
text = text[: match.start(1)] + json.dumps(plan, ensure_ascii=False, indent=2) + text[match.end(1):]
path.write_text(text, encoding="utf-8", newline="\n")
print("plan arch pin", plan["arch"])
