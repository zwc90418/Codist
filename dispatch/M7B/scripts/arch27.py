import json
from pathlib import Path

from codist import review_placeholder
from codist.arch_schema import content_digest, parse as parse_arch

PRD = {
    "id": "PRD-0001",
    "rev": 36,
    "hash": "8569d3809638e5e13707e2a415d75ad3d8ae387ca0cbba792fa90a4c662b84bf",
}
p = Path("arch/ARCH-0001.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_arch(text)
assert block is not None and not findings, findings
block["revision"] = 27
block["prd"] = dict(PRD)
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-22T10:00:00+08:00",
    "capability_ref": "operator@2026-11-22T09:00+08:00:M7B-T0-A",
    "reason": "M7B T0：ARCH rev27 只把 PRD pin 从 rev35 跟到 rev36（T0 复审修订）；模块与 ADR 不变。",
}
lines = text.splitlines(keepends=True)
opening = next(i for i, line in enumerate(lines) if line.strip() == "```codist-arch")
closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
p.write_text("".join(lines[: opening + 1]) + body + "".join(lines[closing:]), encoding="utf-8", newline="\n")
digest = content_digest(block)
review_placeholder.write_placeholder(".", review_placeholder.make_placeholder(
    "arch", "ARCH-0001", 27, digest,
    reason="ARCH rev27 只重钉 PRD36；独立复审待 T0 复审轮。",
    target_milestone="M7B", created_by="supervisor", at="2026-11-22T10:00:00+08:00",
))
print(digest)
