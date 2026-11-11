"""写 (PRD rev30, ARCH rev16) 的 minor 影响面记录。"""

from __future__ import annotations

import json
import re
import subprocess
import pathlib

from codist import arch_impact

ROOT = pathlib.Path(r"F:\codist")
base_text = subprocess.run(
    ["git", "-C", str(ROOT), "show", "HEAD:arch/ARCH-0001.md"], capture_output=True
).stdout.decode("utf-8")
head_text = (ROOT / "arch" / "ARCH-0001.md").read_text(encoding="utf-8")


def block_of(text: str) -> dict:
    match = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
    return json.loads(match.group(1))


base, head = block_of(base_text), block_of(head_text)
diff = arch_impact.diff_blocks(base, head)
candidates = arch_impact.candidate_set(diff)

affected = {
    "components": sorted(set(candidates["components"]) | {
        "review", "adapters", "spec-drawing", "ownership", "gates", "closure", "dispatch", "spec-arch", "spec-prd",
    }),
    "modules": sorted(set(candidates["modules"])),
    "milestones": ["M5C", "M6"],
    "drawings": [],
}

record = arch_impact.make_record(
    value=arch_impact.pair("PRD-0001", 30, "ARCH-0001", 16),
    level="minor",
    affected=affected,
    diff=diff,
    summary="PRD rev30 新增 REQ-124..139 并改写 REQ-15/18/19/57/108；ARCH rev16 重钉并加 7 个评审模块，组件集合不变",
    rationale="只新增模块、无删除/换层与组件增删；影响面限定到新模块与评审相关组件，未完工图纸不需重钉",
    decided_by="supervisor",
    at="2026-11-11T21:20:00+08:00",
    capability_ref="operator@2026-11-11T20:20+08:00:M5C 与 M6 需求及计划由督导代签（操作员本会话明确授权）",
)
problems = arch_impact.validate_record(record)
print("problems", problems)
if not problems:
    path = arch_impact.write_record(ROOT, record)
    print("wrote", path)
