"""Build DRW-0016 rev3 from the registered rev2 source.

Only repairs the r3 review findings:
- P1: T12 consumer wiring (dispatch/registration/closure/CLI) and deliverables.
- P3: body text that still said c1…c7 / treated AC-140/c8 as pending.

The target block keeps its rev2 shape; only revision/confirmation and the
repair fields change. Run from the repo root.
"""

from __future__ import annotations

import json
import pathlib
import re

from codist.drawing_schema import drawing_hash

ROOT = pathlib.Path(r"F:\codist")
SOURCE = ROOT / "drawings" / "DRW-0016.md"
TARGET = ROOT / "drawings" / "DRW-0016.rev3.md"
BLOCK = re.compile(r"(```codist-drawing\n)(\{.*?\})(\n```)", re.S)

text = SOURCE.read_text(encoding="utf-8")


def replace_once(old: str, new: str, *, label: str) -> None:
    global text
    if text.count(old) != 1:
        raise SystemExit(f"{label}: expected exactly one match, got {text.count(old)}")
    text = text.replace(old, new, 1)


# ---- body: header ---------------------------------------------------------- #
replace_once(
    """# DRW-0016 M6：评审工具本体 + 审计缺口修复（rev2，codist/drawing@7）

> 本文件是 `DRW-0016` 的 **rev2**，机器块 `revision: 2`、`schema: codist/drawing@7`；
> 由 `py -m codist.drawing amend drawings/DRW-0016.rev2.md --reason scope --of 1` 注册。
> 钉 **PRD-0001 rev30**（`c2b9b9bb…`）与 **ARCH-0001 rev16**（`68dbb623…`），两个值都取自
> `prd/REGISTRY.json` 与 `arch/ARCH-0001.md` 的注册产物，不凭记忆。
>
> 本图是施工合同，不是交付收据。22 条 AC 全部是 `cases` 形态，每条由**唯一一个任务整条认领**；
> 本图只做静态检查，真正的逐 case 执行与留痕在收口（`codist.closure`，REQ-116）。
> 收据落 `dispatch/DRW-0016/T01…T12/receipt.md`，本轮的注册收据在 `dispatch/DRW-0016/rev2/receipt.md`。
""",
    """# DRW-0016 M6：评审工具本体 + 审计缺口修复（rev3，codist/drawing@7）

> 本文件是 `DRW-0016` 的 **rev3**，机器块 `revision: 3`、`schema: codist/drawing@7`；
> 由 `py -m codist.drawing amend drawings/DRW-0016.rev3.md --reason repair --of 2` 注册。
> 钉 **PRD-0001 rev30**（`c2b9b9bb…`）与 **ARCH-0001 rev16**（`68dbb623…`），两个值都取自
> `prd/REGISTRY.json` 与 `arch/ARCH-0001.md` 的注册产物，不凭记忆。
>
> 本版只修 rev2 复审判出的 P1（T12 四个消费面接线）与 P3（正文里的 c8/旧说法），
> scope（22 REQ / 22 AC）与 milestone M6 未动。本图是施工合同，不是交付收据；
> 22 条 AC 全部是 `cases` 形态，每条由**唯一一个任务整条认领**。
> 本图只做静态检查，真正的逐 case 执行与留痕在收口（`codist.closure`，REQ-116）。
> 收据落 `dispatch/DRW-0016/T01…T12/receipt.md`，rev3 的注册收据在 `dispatch/DRW-0016/rev3/receipt.md`。
""",
    label="header",
)

# ---- body: task table ----------------------------------------------------- #
replace_once(
    "| T12 | REQ-131、REQ-137、REQ-138、REQ-139 / AC-156、AC-162…AC-164 | P0–P3 门与债 + argue + 争议三段 + 历史只读 |",
    "| T12 | REQ-131、REQ-137、REQ-138、REQ-139 / AC-156、AC-162…AC-164 | P0–P3 门与债 + argue + 争议三段 + 历史只读；dispatch/registration/closure 三个消费者接线 |",
    label="task table T12",
)

# ---- body: @7 rules ------------------------------------------------------- #
replace_once(
    "- **wiring 负例绑码**：本图 18 条新 wiring（EP-08 与两个消费者）与 rev1 的 15 条旧 wiring 都带 `negative.error_code`，",
    "- **wiring 负例绑码**：本图 20 条新 wiring（EP-08 / EP-09、dispatch、registration、closure 各自一条）与 rev1 的 15 条旧 wiring 都带 `negative.error_code`，",
    label="wiring count",
)

replace_once(
    """  会返回、且已登记的 `E_CMD_NOT_PORTABLE`，把码表缺口记在收据的未证明事项里。
- **AC case 点名**：""",
    """  会返回、且已登记的 `E_CMD_NOT_PORTABLE`，把码表缺口记在收据的未证明事项里。
- **T12 的四个消费面**：共享判定只有一处 `review_checks#gates`（service）；CLI `review#gates` 只做参数与退出码，
  `dispatch#once` 在 runner 前、`prd_registration#write_confirmation` 在写确认前、`closure#run_cases` 在收口执行前
  各自消费它。`dispatch` 没有 CLI，真实入口是 API `src/codist/dispatch.py:once`；本图用 `EP-09`（kind=api）
  把「T12 的消费者测试直接调 once」登记为可执行入口，不伪造派工 CLI。
- **AC case 点名**：""",
    label="consumer bullet",
)

# ---- body: known boundaries / P3 ------------------------------------------ #
replace_once(
    """- AC-132/c5 的测试方法（`test_c5_pass_with_notes_registrable`）由 T02 施工轮补齐；AC-140/c8 在
  `tests/test_audit_fixes.py` 已有真实测试，不算待补。本图只声明交付与覆盖，不把「测试还没写」当成已通过。
  AC-132/c5 的 PRD criterion 与 `test_c5_pass_with_notes_registrable` 的方法名不一致
  （criterion 说 @1 不得放行），这是 PRD rev30 的文本债，本图不改 `prd/`，记在收据的未证明事项里。
- 出图不执行任何 case；red 探针在施工轮前应保持失败，施工轮再逐组转绿。
""",
    """- AC-140/c8 在 `tests/test_audit_fixes.py` 已有真实测试（T01 的 C-01/C-02/C-04 点名），不是待补；
  AC-132/c5 的测试方法（`test_c5_pass_with_notes_registrable`）由 T02 施工轮补齐。
  本图只声明交付与覆盖，不把「测试还没写」当成已通过。
  AC-132/c5 的 PRD criterion 与 `test_c5_pass_with_notes_registrable` 的方法名不一致
  （criterion 说 @1 不得放行），这是 PRD rev30 的文本债，本图不改 `prd/`，记在收据的未证明事项里。
- rev3 相对 rev2 只修 r3 复审的 P1/P3：补 `dispatch` 模块与 `EP-09`、把 W-31/W-32/W-33 的共享门目标统一到
  `review_checks#gates`、补 W-34/W-35 两条消费者边、把 T12 的消费者改动落到模块符号；22 REQ / 22 AC、
  12 个任务与 milestone M6 均未改。
- 出图不执行任何 case；red 探针在施工轮前应保持失败，施工轮再逐组转绿。
""",
    label="P3 boundary",
)

# ---- body: P3 c1…c7 leftovers --------------------------------------------- #
replace_once(
    '"action": "AC-140 入口实跑：收口按 case 逐条执行并逐条留痕（c1…c7 七条断言在同一组里）"',
    '"action": "AC-140 入口实跑：收口按 case 逐条执行并逐条留痕（c1…c8 八条断言在同一组里）"',
    label="T01 C-01 action",
)
replace_once(
    '"action": "AC-140 的收据面实跑：CasesExecution 的 c1…c7（全过、未执行、退出码不符、两次收据逐字相同、setup 失败阻断、setup 进收据、整条认领）"',
    '"action": "AC-140 的收据面实跑：CasesExecution 的 c1…c8（全过、未执行、退出码不符、两次收据逐字相同、setup 失败阻断、setup 进收据、整条认领）"',
    label="T01 C-04 action",
)

# ---- machine block -------------------------------------------------------- #
match = BLOCK.search(text)
if match is None:
    raise SystemExit("machine block not found")
block = json.loads(match.group(2))
block["revision"] = 3

architecture = block["architecture"]

# 1) real dispatch module (API entry, service layer; DRW-0011/0014 own the module)
modules = architecture["modules"]
if not any(module.get("id") == "dispatch" for module in modules):
    modules.append(
        {
            "id": "dispatch",
            "layer": "service",
            "path_prefix": "src/codist/dispatch.py",
            "responsibility": "派工单次执行 once：读 spec、落 requested/ended 事件、跑 runner；T12 在 runner 之前消费 P0–P3 共享门",
            "change_reason": "M6/REQ-131：P0/P1 未清时必须挡派工，而派工的唯一真实入口是 API dispatch.once（没有 CLI）",
        }
    )

# 2) EP-09: the real dispatch API has no CLI; its executable entry is the T12
#    consumer test that calls once() directly.
entrypoints = architecture["entrypoints"]
entrypoints.append(
    {
        "id": "EP-09",
        "kind": "api",
        "created_by": "T12",
        "invoke": "{python} -m unittest tests.test_m6_review.ReviewGatesConsumers",
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {
            "cmd": "{python} -m unittest tests.test_m6_review.ReviewGatesConsumers",
            "expect_exit": 0,
        },
    }
)

# 3) consumer wiring edges: one per real consumer, all resolving to the service gate.
wiring = architecture["wiring"]
by_id = {edge["id"]: edge for edge in wiring}

by_id["W-31"].update(
    {
        "from": "dispatch#once",
        "to": "review_checks#gates",
        "negative_case": "P1 未清时 dispatch.once 必须不跑 runner、不写 requested 事件；dispatch 没有 CLI，负例由消费者测试内部断言拒绝（测试退 0 表示拒绝成立）",
        "e2e": {
            "cmd": "{python} -m unittest tests.test_m6_review.ReviewGatesConsumers",
            "expect_exit": 0,
        },
        "negative": {
            "cmd": "{python} -m unittest tests.test_m6_review.ReviewGatesConsumers.dispatch_p1",
            "expect_exit": 0,
            "error_code": "E_REVIEW_DEBT_SHAPE",
        },
    }
)
by_id["W-32"].update(
    {
        "from": "closure#run_cases",
        "to": "review_checks#gates",
        "e2e": {
            "cmd": "{python} -m unittest tests.test_m6_review.ReviewGatesConsumers",
            "expect_exit": 0,
        },
    }
)
by_id["W-33"].update(
    {
        "from": "prd_registration#write_confirmation",
        "to": "review_checks#gates",
        "e2e": {
            "cmd": "{python} -m unittest tests.test_m6_review.ReviewGatesConsumers",
            "expect_exit": 0,
        },
    }
)

wiring.append(
    {
        "id": "W-34",
        "from": "entrypoint:EP-09",
        "to": "dispatch#once",
        "negative_case": "dispatch 没有 CLI：EP-09 是 API 入口，唯一承载命令是 T12 直接调 once 的消费者测试；P1 拒绝与 W-31 共用同一条命令（同一条命令）",
        "e2e": {
            "cmd": "{python} -m unittest tests.test_m6_review.ReviewGatesConsumers",
            "expect_exit": 0,
        },
        "negative": {
            "cmd": "{python} -m unittest tests.test_m6_review.ReviewGatesConsumers.dispatch_p1",
            "expect_exit": 0,
            "error_code": "E_REVIEW_DEBT_SHAPE",
        },
    }
)
wiring.append(
    {
        "id": "W-35",
        "from": "review#gates",
        "to": "review_checks#gates",
        "negative_case": "CLI 层 review#gates 只做参数与退出码：P1 未清时仍必须由共享门拒绝并退 2",
        "e2e": {
            "cmd": "{python} -m unittest tests.test_m6_review.ReviewGates",
            "expect_exit": 0,
        },
        "negative": {
            "cmd": "{python} -m codist.review check --type drawing tests/fixtures/review/p1-open-cli",
            "expect_exit": 2,
            "error_code": "E_REVIEW_DEBT_SHAPE",
        },
    }
)

# 4) T12 declarations/deliverables: consumers land on real symbols.
t12 = next(task for task in block["tasks"] if task["task_id"] == "T12")
t12["declarations"]["authority_of"] = [
    "review#gates",
    "review#argue",
    "review#waive",
    "review_checks#gates",
    "dispatch#once",
    "review_channel#argue_event",
    "review_store#history",
]

for deliverable in t12["deliverables"]:
    if deliverable["id"] == "D-07":
        deliverable["name"] = "src/codist/review_checks.py"
        deliverable["shape"] = (
            "review_checks#gates：P0–P3 的共享判定（service）；CLI review#gates 只做参数与退出码，"
            "dispatch.once / prd_registration.write_confirmation / closure.run_cases 在各自入口调用，"
            "四个消费面不得各写一套判定"
        )
        deliverable["infrastructure"] = {
            "owner": "review_checks",
            "reason": "交付物归宿：src/codist/review_checks.py；T12 在同文件的 gates 符号上扩展",
        }
    if deliverable["id"] == "D-04":
        deliverable["shape"] = (
            "ReviewGates / ReviewGatesConsumers / ReviewArgue / ReviewHistory 四组断言：分级、"
            "CLI+dispatch+registration+closure 四个消费面（后三个直接调真实符号）、argue 与历史；"
            "ReviewGatesConsumers 不伪造 dispatch CLI"
        )

t12["deliverables"].extend(
    [
        {
            "id": "D-08",
            "kind": "artifact",
            "name": "src/codist/dispatch.py",
            "shape": "dispatch#once（service，API 入口，无 CLI）：runner 前调用 review_checks#gates，P0/P1 拒绝派工且不写 requested 事件；T12 改这个符号，不改派工主流程",
            "req_refs": ["REQ-131"],
            "infrastructure": {
                "owner": "dispatch",
                "reason": "交付物归宿：src/codist/dispatch.py；T12 只加共享门调用",
            },
        },
        {
            "id": "D-09",
            "kind": "artifact",
            "name": "src/codist/prd_registration.py",
            "shape": "prd_registration#write_confirmation：写确认前调用 review_checks#gates；pass-with-notes 可注册并把 P2 债（owner/到期）登记进收口债，缺项或 fail 只登记为债",
            "req_refs": ["REQ-131"],
            "infrastructure": {
                "owner": "prd_registration",
                "reason": "交付物归宿：src/codist/prd_registration.py；T12 在写确认前加共享门",
            },
        },
        {
            "id": "D-10",
            "kind": "artifact",
            "name": "src/codist/closure.py",
            "shape": "closure#run_cases：收口执行前调用 review_checks#gates，未清零的 P2 债必须拒绝收口；不得用退出码代替门判定",
            "req_refs": ["REQ-131"],
            "infrastructure": {
                "owner": "closure",
                "reason": "交付物归宿：src/codist/closure.py；T12 在收口入口加共享门",
            },
        },
    ]
)

t12["expected"][0]["assert"] = (
    "ReviewGates c1…c4、ReviewGatesConsumers、ReviewArgue c1…c4、ReviewHistory c1…c4、"
    "Dispute c1…c4 与 DisputeFilter 全绿：P0–P3 分级且由 CLI review#gates、dispatch.once、"
    "registration、closure 四个消费面共同消费 review_checks#gates，argue 不冒充已清、"
    "历史只读、争议三段"
)
t12["must_not"].append(
    "不得让 dispatch/registration/closure 各写一套 P0–P3 判定，共享门只保留 review_checks#gates 一处"
)

c06 = next(step for step in t12["steps"] if step["run"]["id"] == "C-06")
c06["do"] = (
    "从 dispatch/registration/closure 三个真实消费面跑 ReviewGatesConsumers：测试直接调 dispatch.once、"
    "prd_registration.write_confirmation、closure.run_cases，断言 P1 不派工、P2 可派工但不收口、"
    "pass-with-notes 注册并记债"
)
c06["action"] = c06["do"]
c06["expect"] = (
    "tests.test_m6_review.ReviewGatesConsumers 退出 0：直接调 src/codist/dispatch.py:once、"
    "prd_registration#write_confirmation、closure#run_cases 三个真实符号，三者都消费 "
    "review_checks#gates（没有 CLI 的 dispatch 不伪造 CLI），AC-156/c1 AC-156/c2 AC-156/c3 AC-156/c4"
)

# 5) revision-3 signature (hash excludes confirmation).
block["confirmation"] = {
    "by": "supervisor",
    "at": "2026-11-12T21:20:00+08:00",
    "capability_ref": "arch/grants/GRANT-M5C-M6-2026-11-12.json#grant_id",
    "drawing_hash": "",
}
block["confirmation"]["drawing_hash"] = drawing_hash(block)

rendered = json.dumps(block, indent=2, ensure_ascii=False)
text = text[: match.start(2)] + rendered + text[match.end(2) :]
TARGET.write_text(text, encoding="utf-8")
print("wrote", TARGET)
print("revision", block["revision"])
print("drawing_hash", block["confirmation"]["drawing_hash"])
