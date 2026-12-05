"""DRW-0047 rev2 -> rev3：把两处基线回归的修复并进 T02 的声明写集。

依据：T02 首轮的 propose(repair) 实测（run d4b07c8b）——
- `tests.test_supervisor_wake` 25F+2E、`tests.test_p2_debt_gate` 5F，根因在 `src/codist/review_channel.py`
  `_allowed_groups` 与 `probe()` 在 legacy reviewers.json 与 agents.json 并存时的优先级不一致；
- `tests.test_supervisor_preview.py:407` 断言的是 DRW-0045 之前的自评审指引文案。
两者都不在 T02 原写集内，T02 的门禁 C-07/C-08/C-10/C-11 必红。

只改 T02 的 declarations.modified（加两条）与 deliverables（加两条说明），
traces / expected / done_when.evidence 逐字不动。
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

root = Path(r"F:\codist")
sys.path.insert(0, str(root / "src"))
from codist.declarations import drawing_hash  # noqa: E402

NOW = datetime.now(tz=timezone(timedelta(hours=8))).replace(microsecond=0)
AT = NOW.isoformat()
CAP = "operator@2026-11-29:f01-spec-narrow#DRW47"
REV, OF = 3, 2

src = root / "drawings/DRW-0047.md"
text = src.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
assert match, "drawing block not found"
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]

tasks = {task["task_id"]: task for task in block["tasks"]}
t02 = tasks["T02"]

modified = t02["declarations"]["modified"]
paths = {item["path"] for item in modified}
extra = [
    {
        "path": "src/codist/review_channel.py",
        "reason": (
            "T02 基线回归：legacy reviewers.json 与 agents.json 并存时，_allowed_groups 取 agents.json 的组，"
            "而 probe() 报的是 reviewers.json 的 kind，导致合法评审被判 malformed_report（wake 套件 25F+2E、"
            "p2 债跑道 5F）。只改这一处取组口径，净增 0"
        ),
    },
    {
        "path": "tests/test_supervisor_preview.py",
        "reason": (
            "T02 基线回归：第 407 行仍断言 DRW-0045 之前的自评审指引文案；只把该断言的字面量同步为新文案，"
            "断言条数与检查意图不变，不删不改其它断言"
        ),
    },
]
for item in extra:
    if item["path"] not in paths:
        modified.append(item)

block["revision"] = REV
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)

body = json.dumps(block, ensure_ascii=False, indent=2)
draft = root / "dispatch/M9/DRAW-0047-rev3/DRW-0047.rev3.draft.md"
draft.parent.mkdir(parents=True, exist_ok=True)
draft.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
print("revision", block["revision"], "hash", block["confirmation"]["drawing_hash"])
print("T02 modified paths:", [item["path"] for item in t02["declarations"]["modified"]])

from codist.review_placeholder import make_placeholder  # noqa: E402

placeholder = root / "reviews/DRW-0047.rev3.placeholder.json"
placeholder.write_text(
    json.dumps(
        make_placeholder(
            "drawing", "DRW-0047", REV, block["confirmation"]["drawing_hash"],
            reason="rev3：把两处基线回归（review_channel 取组口径、preview 测试文案）并入 T02 声明写集",
            target_milestone="M9", created_by="supervisor", at=AT,
        ),
        ensure_ascii=False, indent=2,
    ),
    encoding="utf-8", newline="\n",
)
print("placeholder:", placeholder.relative_to(root))

dry = root / "dispatch/DRW-0047/dry-run.md"
lines = dry.read_text(encoding="utf-8").split("\n")
assert lines[0].startswith("drawing_hash:") and lines[1].startswith("at:"), lines[:2]
lines[0] = f"drawing_hash: {block['confirmation']['drawing_hash']}"
lines[1] = f"at: {AT}"
dry.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("dry-run synced; AT", AT)
