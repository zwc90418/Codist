"""ARCH rev41：新增 3 个 planned 模块（judge/authority/converge）。

只改机器块的四处 + 追加 rev41 变更说明；不改任何既有模块状态、层、边、ADR、technology。
自带 round-trip 校验：若 rev40 解析后重排与原块逐字节不同则中止（避免格式漂移）。
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

PATH = Path(r"F:\codist\arch\ARCH-0001.md")
text = PATH.read_text(encoding="utf-8")

m = re.search(r"```codist-arch\n(.*?)\n```", text, re.S)
if not m:
    sys.exit("no codist-arch fence")
raw = m.group(1)
block = json.loads(raw)

rendered = json.dumps(block, ensure_ascii=False, indent=2)
if rendered != raw:
    # 先试一次带尾随换行差异的宽容比较
    if rendered.rstrip("\n") != raw.rstrip("\n"):
        print("round-trip mismatch; first diff:")
        for i, (a, b) in enumerate(zip(rendered.splitlines(), raw.splitlines())):
            if a != b:
                print(f"  line {i+1}\n  rendered: {a!r}\n  original: {b!r}")
                break
        print(f"lengths rendered={len(rendered)} raw={len(raw)}")
        sys.exit("abort: format would drift")

if block["revision"] != 40:
    sys.exit(f"expected rev40, got {block['revision']}")

NEW = [
    {
        "id": "supervisor_judge",
        "component": "supervisor",
        "layer": "domain",
        "status": "planned",
    },
    {
        "id": "supervisor_authority",
        "component": "supervisor",
        "layer": "domain",
        "status": "planned",
    },
    {
        "id": "supervisor_converge",
        "component": "supervisor",
        "layer": "domain",
        "status": "planned",
    },
]
have = {item["id"] for item in block["modules"]}
for item in NEW:
    if item["id"] in have:
        sys.exit(f"module already present: {item['id']}")

block["modules"] = block["modules"] + NEW
block["revision"] = 41
block["title"] = "M9b 规划：新增 judge/authority/converge 三个 planned 模块（rev41）"

at = datetime.now().astimezone().isoformat(timespec="seconds")
block["confirmation"] = {
    "by": "supervisor",
    "at": at,
    "capability_ref": "operator@2026-11-25:unattended-M9#ARCH41",
    "reason": (
        "M9b 出图前件：DRW-0029（代决权与四禁区、未收敛阶梯、判断接口、单动作 tick）需要的三个域模块在 ARCH 里没有名字，"
        "而 supervisor.py（396/400）、supervisor_budget.py（396/400）与其余 supervisor 子模块均已顶格，无处安放。"
        "本版只增 supervisor_judge / supervisor_authority / supervisor_converge 三个 planned 条目（layer=domain，component=supervisor），"
        "M9 target_state 行的模块清单与「规划模块数」同步由 12 改 15。PRD pin 仍 rev40；组件、层、层间边、ADR、technology、build_buy、"
        "current_state、gaps、migrations、其余 150 个模块与既有模块状态一字未改、零删除——不命中四条 ARCH 禁区。"
    ),
}

rows = block["target_state"]
m9 = [row for row in rows if row.get("id") == "M9"]
if len(m9) != 1:
    sys.exit(f"expected exactly one M9 target_state row, got {len(m9)}")
row = m9[0]
row["modules"] = row["modules"] + [item["id"] for item in NEW]
before = "12 个规划模块收口前全部转正为 existing。"
after = "15 个规划模块收口前全部转正为 existing。"
if before not in row["statement"]:
    sys.exit("M9 statement anchor not found")
row["statement"] = row["statement"].replace(before, after)

new_raw = json.dumps(block, ensure_ascii=False, indent=2)
text = text[: m.start(1)] + new_raw + text[m.end(1) :]

SECTION = """## rev41 变更说明（M9b 规划：新增 `judge`/`authority`/`converge` 三个 planned 模块）

> 触发：`DRW-0029`（代决权与四禁区、未收敛轮键阶梯、判断接口、单动作 tick）要落三个**新**域模块，但 ARCH rev40 里没有它们的名字，
> 而 `supervisor.py`（396/400）与 `supervisor_budget.py`（396/400）都已顶格，`supervisor_reconcile`/`supervisor_queue`/`supervisor_wake`
> 各有明确职责，塞进去只会破坏「按共同变更理由切分」。出图前先登记名字，是 rev33 立过的先例（先 `planned`，投产后再逐一转正）。

> 变更范围：**只动四处** —— ① `revision` **40 → 41**、`title` 跟版；
> ② `modules` 追加 `supervisor_judge` / `supervisor_authority` / `supervisor_converge`（均 `component=supervisor`、`layer=domain`、`status=planned`）；
> ③ M9 的 `target_state` 行模块清单 +3、「12 个规划模块」改「15 个规划模块」；
> ④ `confirmation` 按真实墙钟由 `supervisor` 凭 `operator@2026-11-25:unattended-M9#ARCH41` 代签，并追加本节。

> **不动的部分**：`prd` pin 仍 **rev40**（`54fae0af…`）；`components`（含 `supervisor` 组件的 `req_refs` 与三条边界反例）、
> `layers` 与层间依赖边、`adrs`（29 条）、`technology`、`build_buy`、`current_state`、`gaps`、`migrations`、
> 既有 **150 个模块**（含尚未转正的 `supervisor_brief`/`supervisor_lease`/`supervisor_handover`/`supervisor_preview`/`supervisor_adhoc`）
> 的状态位**一字未改，零删除** —— 不命中四条 ARCH 禁区（不是删/推翻 ADR、不是删层或既有层间边、不是增删 technology）。

> 影响面：新模块暂无落盘文件，`arch check` 不会因本版转红；`DRW-0025` rev1 钉 rev34、`DRW-0026…0030` 若钉 rev40 时本版已存在，
> 由 `drawing_arch_pin` 按影响面判定是否 stale，本版不预设。

"""
anchor = "## rev40 变更说明"
idx = text.index(anchor)
text = text[:idx] + SECTION + text[idx:]

PATH.write_text(text, encoding="utf-8", newline="\n")
print("rev41 written; modules:", len(block["modules"]), "| planned:", sum(1 for x in block["modules"] if x["status"] == "planned"))
print("confirmation at:", at)
