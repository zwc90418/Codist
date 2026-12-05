import json
from pathlib import Path

from codist.arch_schema import content_digest, parse as parse_arch

p = Path("arch/ARCH-0001.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_arch(text)
assert block is not None and not findings, findings
materialized = {"debt_due", "slice_digest", "impact_points", "impact_cone_inputs", "impact_cone"}
for module in block["modules"]:
    if module.get("id") in materialized:
        module["status"] = "existing"
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-22T09:18:00+08:00",
    "capability_ref": "operator@2026-11-22T09:00+08:00:M7B-T0-A",
    "reason": "M7B T0：T1-T3 已先落盘的 5 个模块如实登记 existing；alignment 仍 planned，T6 再转正。",
}
lines = text.splitlines(keepends=True)
opening = next(i for i, line in enumerate(lines) if line.strip() == "```codist-arch")
closing = next(i for i in range(opening + 1, len(lines)) if lines[i].strip() == "```")
body = json.dumps(block, ensure_ascii=False, indent=2) + "\n"
p.write_text("".join(lines[: opening + 1]) + body + "".join(lines[closing:]), encoding="utf-8", newline="\n")
print(content_digest(block))
