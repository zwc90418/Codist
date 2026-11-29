"""DRW-0047 rev4 -> rev5：T04 的属主改为新接线 W-08 的 supervisor#_wake_receipt，T02 原样保留。

rev4 里 T04 占的是 T02 的 `supervisor#_publish_wake`，会让已受理的 T02 块变化（amend 判 E_AMEND_DROPS_ACCEPTED）。
rev5 改成：T02 四个属主一字不动，新加接线 W-08 指向 `supervisor#_wake_receipt`，T04 只占这一条。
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
from codist.review_placeholder import make_placeholder  # noqa: E402

NOW = datetime.now(tz=timezone(timedelta(hours=8))).replace(microsecond=0)
AT = NOW.isoformat()
CAP = "operator@2026-11-29:f01-spec-narrow#DRW47"
REV, OF = 5, 4

src = root / "drawings/DRW-0047.md"
text = src.read_text(encoding="utf-8")
match = re.search(r"```codist-drawing\r?\n(\{.*?\})\r?\n```", text, re.S)
block = json.loads(match.group(1))
assert block["revision"] == OF, block["revision"]

t04 = next(t for t in block["tasks"] if t["task_id"] == "T04")
t04["declarations"]["authority_of"] = ["supervisor#_wake_receipt"]
t04["order_reason"] = (
    "T02 验收时评审留下 F-07（P2，supervisor.py:117）：替换包写成后若最终收据没写成，"
    "重试既不能把新包认作已投递，也不能再用旧包身份替换它，恢复路径直接报 conflict。"
    "F-07 的修法要动收据核对条件，而 T02 已验收、整块冻结（改它会被判 E_AMEND_DROPS_ACCEPTED），"
    "所以另开本任务承接：只改收据核对这一处并补一条第二笔写入失败的用例，不动 T02 已验的其它分支。"
)

w08 = {
    "id": "W-08",
    "from": "entrypoint:EP-02",
    "to": "supervisor#_wake_receipt",
    "negative_case": (
        "同一条命令 shared-by-design：收据核对与唤醒投递同属 EP-02 的唤醒边。若替换包写成后收据缺失的重试仍按"
        "包字节逐字相等判定、或仍以 unrelated wake_packet 报 conflict，本边负例必须仍红。"
    ),
    "e2e": {"cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0},
    "negative": {"cmd": "{python} -m unittest tests.test_supervisor_wake", "expect_exit": 0, "error_code": "E_FIELD_OUT_OF_RANGE"},
}
if not any(w["id"] == "W-08" for w in block["architecture"]["wiring"]):
    block["architecture"]["wiring"].append(w08)

for entrypoint in block["architecture"]["entrypoints"]:
    if entrypoint.get("id") == "EP-02":
        entrypoint["resolution_by"] = ["T04"]

block["revision"] = REV
block["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": ""}
block["confirmation"]["drawing_hash"] = drawing_hash(block)

body = json.dumps(block, ensure_ascii=False, indent=2)
draft = root / "dispatch/M9/DRAW-0047-rev5/DRW-0047.rev5.draft.md"
draft.parent.mkdir(parents=True, exist_ok=True)
draft.write_text(text[: match.start(1)] + body + text[match.end(1):], encoding="utf-8", newline="\n")
print("revision", block["revision"], "hash", block["confirmation"]["drawing_hash"])

placeholder = root / "reviews/DRW-0047.rev5.placeholder.json"
placeholder.write_text(
    json.dumps(
        make_placeholder(
            "drawing", "DRW-0047", REV, block["confirmation"]["drawing_hash"],
            reason="rev5：T04 属主改为新接线 W-08 的 supervisor#_wake_receipt，T02 声明不动",
            target_milestone="M9", created_by="supervisor", at=AT,
        ),
        ensure_ascii=False, indent=2,
    ),
    encoding="utf-8", newline="\n",
)
dry = root / "dispatch/DRW-0047/dry-run.md"
lines = dry.read_text(encoding="utf-8").split("\n")
lines[0] = f"drawing_hash: {block['confirmation']['drawing_hash']}"
lines[1] = f"at: {AT}"
dry.write_text("\n".join(lines), encoding="utf-8", newline="\n")
print("placeholder + dry-run synced; AT", AT)
