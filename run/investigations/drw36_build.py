"""生成 DRW-0036（rev1）：delta 复审契约可执行。用：py -X utf8 run/investigations/drw36_build.py <at>"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path("src").resolve()))
from codist.declarations import drawing_hash  # noqa: E402

PRD_HASH = "72944783618d535635e1f70ce3176d233016b135c2768650fa006bee66271181"
ARCH_HASH = "68f57278cd69a580ef2f7a9e4f8d4ee08c92566a74f4848c07a6b7f2cc5dbd34"
CAP = "operator@2026-11-27:unattended-M9#DRW-0036-delta-review"
AT = sys.argv[1] if len(sys.argv) > 1 else "2026-11-28T00:10:00+08:00"
LENS = "tests.test_review_lenses"

LAYERS = [
    {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain", "io"], "must_not_depend_on": ["cli", "adapter", "agent"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": ["adapter", "agent"]},
]

MODULES = [{
    "id": "review_lenses",
    "layer": "domain",
    "path_prefix": "src/codist/review_lenses.py",
    "responsibility": "评审镜头（domain）：把通道答案按三栏结构与 delta 语义校验——delta 复审时旧未结 finding 的七个字段"
                      "必须逐字保留、只许填 recheck 与改 status；拒收时报出具体失配字段名，并让提示词把这条契约写清楚",
    "change_reason": "REQ-174 / AC-200：修轮收敛依赖 delta 复审；现在提示词没写「七字段逐字保留」，模型标 resolved 时改了 message，"
                     "导致复审 5/5 被自己的校验拒收、收敛路径断掉（只能重开 baseline）。本图只把契约写清并让报错可诊断，零新增模块",
}]

ENTRYPOINTS = [{
    "id": "EP-01", "kind": "test", "created_by": "T01",
    "invoke": "{python} -m unittest " + LENS,
    "auth": "none", "limits": {"timeout_s": 600},
    "e2e": {"cmd": "{python} -m unittest " + LENS, "expect_exit": 0},
}]

WIRING = [{
    "id": "W-01",
    "from": "entrypoint:EP-01",
    "to": "review_lenses#ReviewLenses",
    "negative_case": "delta 复审里旧未结 finding 被改写却静默通过：只改 message 一个字段也必须被拒收，"
                     "且拒收信息要点名是哪个字段变了——否则修轮只会得到「被替换而不是核对」这种无从下手的一句话。",
    "e2e": {"cmd": "{python} -m unittest " + LENS, "expect_exit": 0},
    "negative": {
        "cmd": "{python} -m unittest " + LENS + ".DeltaRound.test_delta_refusal_names_the_drifted_field",
        "expect_exit": 0,
        "error_code": "E_REVIEW_DEBT_SHAPE",
    },
}]

STEPS = [
    {
        "n": 1, "intent": "red",
        "action": "先把「拒收必须点名失配字段」写成用例",
        "do": "在既有镜头用例文件里新增一个 delta 轮用例：拿上一次报告里的一条未结 finding，只改它的 `message` 一个字段"
              "（其余六个字段逐字不变）当作本轮答案，断言 `_delta` 拒收，且拒收信息里必须出现 `message` 这个字段名；"
              "再补一条正例：七个字段逐字不变、只填 `recheck` 与 `status:resolved` 时必须通过。此步只写用例，不改实现。",
        "expect": "C-01 退出 1：`DeltaRound.test_delta_refusal_names_the_drifted_field` 在 "
                  "`entrypoint:EP-01、review_lenses#ReviewLenses`（W-01）这条边上抛 AssertionError——"
                  "旧实现的拒收信息只有「旧未结 finding 被替换而不是核对：<id>」，不点名失配字段。",
        "run": {"id": "C-01", "cmd": "{python} -m unittest " + LENS, "expect_exit": 1},
    },
    {
        "n": 2, "intent": "green",
        "action": "让拒收可诊断，并把契约写进提示词",
        "do": "把两处改到位：① 七字段比对改成先算失配字段列表，拒收信息里列出具体字段名（校验强度不变，仍逐字比对七字段）；"
              "② 下发给评审模型的 delta 提示词补一句：旧未结 finding 的 lens、path、line、end_line、code、message、rule "
              "七个字段必须逐字保留，只许新增 recheck 并按实情改 status（resolved 还要写核销依据）。"
              "文件行数不得超过 400（现在 398）。",
        "expect": "C-02 退出 0：新增两条用例全绿，既有镜头用例一条不改仍全绿——delta 复审的收敛路径恢复。",
        "run": {"id": "C-02", "cmd": "{python} -m unittest " + LENS, "expect_exit": 0},
    },
    {
        "n": 3, "intent": "green",
        "action": "回归完工分流链 c1（单 tick 一动作、复用轮内报告）",
        "do": "原样执行该验收命令。",
        "expect": "C-03 退出 0：AC-200/c1 一个 tick 只推进一个动作，验收与派工分 tick，复用轮内同一份报告。",
        "run": {"id": "C-03", "cmd": "{python} -m unittest tests.test_supervisor_wake.DirectDispatch."
                "test_one_action_per_tick_reviewing_chain_zero_new_review_and_supervisor", "expect_exit": 0},
    },
    {
        "n": 4, "intent": "green",
        "action": "回归完工分流链 c2（三类异常都生成合法唤醒包）",
        "do": "原样执行该验收命令。",
        "expect": "C-04 退出 0：AC-200/c2 argue_pending、propose_pending、max_rounds_reached 三类异常都生成合法唤醒包。",
        "run": {"id": "C-04", "cmd": "{python} -m unittest tests.test_supervisor_wake.WakePacket."
                "test_three_triggers_and_risk_note_with_unrelated_control", "expect_exit": 0},
    },
    {
        "n": 5, "intent": "green",
        "action": "回归完工分流链 c3（Push 失败退 Pull 且不阻塞）",
        "do": "原样执行该验收命令。",
        "expect": "C-05 退出 0：AC-200/c3 Push 成功与失败回退、非 DSH 宿主不尝试 Push。",
        "run": {"id": "C-05", "cmd": "{python} -m unittest tests.test_supervisor_wake.PushDelivery."
                "test_dsh_push_success_fallback_and_non_dsh_skip", "expect_exit": 0},
    },
    {
        "n": 6, "intent": "green",
        "action": "回归完工分流链 c4（静默超时回收并切组）",
        "do": "原样执行该验收命令。",
        "expect": "C-06 退出 0：AC-200/c4 静默超 stall_timeout_s 被回收并切次优组，连续异常达阈值唤醒督导。",
        "run": {"id": "C-06", "cmd": "{python} -m unittest tests.test_supervisor_wake.Stall."
                "test_channel_switch", "expect_exit": 0},
    },
    {
        "n": 7, "intent": "green",
        "action": "回归评审报告与通道结构校验",
        "do": "原样执行相邻模块的既有用例，确认报告结构、通道答案与镜头判据都没被放宽。",
        "expect": "C-07 退出 0：报告与通道相关的既有用例全绿，镜头判据强度不变。",
        "run": {"id": "C-07", "cmd": "{python} -m unittest tests.test_review_report tests.test_review_channel "
                "tests.test_review_schema tests.test_review_lenses", "expect_exit": 0},
    },
]

TASK = {
    "task_id": "T01",
    "title": "delta 复审契约可执行：七字段逐字保留写进提示词，拒收点名失配字段",
    "kind": "fix-only",
    "depends_on": [],
    "order_reason": "修轮能否收敛取决于 delta 复审：模型被要求「沿用 id 并填 recheck」，但提示词没写七个字段必须逐字保留，"
                    "于是标 resolved 时顺手改了 message，被自家校验拒收（实测 5/5）。这不是放宽校验能解决的——校验是对的，"
                    "缺的是把契约说清楚、把拒收说具体。所以只改镜头模块两处（比对前算失配字段、提示词补一句），行数不超 400。",
    "prerequisite": ["prd_registered(PRD-0001,43)", "milestone_confirmed(M9)"],
    "steps": STEPS,
    "expected": [
        {"id": "X-01", "kind": "machine", "run": "C-02",
         "assert": "AC-200：delta 复审的拒收可诊断——旧未结 finding 被改字段时，拒收信息点名具体字段；"
                   "七字段逐字保留 + recheck 的正例必须通过，修复轮因此能在同一派发内收敛。"},
        {"id": "X-02", "kind": "machine", "run": "C-04",
         "assert": "AC-200/c2：三类异常仍各自生成合法唤醒包；复审修复没有碰坏这条暂停路径。"},
        {"id": "X-03", "kind": "machine", "run": "C-07",
         "assert": "判据不放宽：报告与通道结构校验、镜头七字段比对强度保持原样。"},
    ],
    "must_not": [
        "不得放宽七字段逐字比对（那是防模型偷改既有发现的闸门），只许改报错内容与提示词",
        "不得改 review.py、review_schema.py、review_report.py、review_debt.py、submit.py、supervisor_wake.py、channel_adapter.py",
        "不得改 .codist/agents.json（探针与通道配置不归本图）",
        "不得改既有用例断言（只许新增用例）",
        "不得为腾行数删改判据或做纯格式化压缩；文件不得超过 400 行",
    ],
    "deliverables": [
        {"id": "D-01", "kind": "artifact", "name": "src/codist/review_lenses.py",
         "shape": "delta 七字段比对改为「先算失配字段、再拒收并点名」；提示词补一句七字段逐字保留的契约",
         "infrastructure": {"owner": "review_lenses",
                            "reason": "既有 domain 模块（ARCH rev47 component=review、layer=domain、status=existing）；只改校验与提示词，不新建模块。"},
         "req_refs": ["REQ-174"]},
        {"id": "D-02", "kind": "artifact", "name": "tests/test_review_lenses.py",
         "shape": "新增两条 delta 用例：改一个字段必须被点名拒收、七字段不变的正例通过",
         "infrastructure": {"owner": "T01", "reason": "既有镜头用例文件（DRW-0024 交付）；本图只在其中追加用例，不改既有断言。"},
         "req_refs": ["REQ-174"]},
        {"id": "D-03", "kind": "artifact", "name": "tests/",
         "shape": "只读复用既有离线用例集：相邻模块原样执行，不改内容",
         "infrastructure": {"owner": "T01", "reason": "回归证据复用既有测试目录（不改内容），本图只执行。"},
         "req_refs": ["REQ-174"]},
    ],
    "done_when": {
        "evidence": ["C-01", "C-02", "C-03", "C-04", "C-05", "C-06", "C-07"],
        "fail": [
            "改了一个字段仍被静默通过（校验被放宽）",
            "拒收信息仍然不点名失配字段",
            "提示词仍未写清七字段逐字保留",
            "镜头文件超过 400 行，或改了本图之外的模块",
        ],
    },
    "traces": {"prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
               "req_refs": ["REQ-174"], "ac_refs": ["AC-200"]},
    "touches": [],
    "declarations": {
        "authority_of": ["review_lenses#ReviewLenses"],
        "owners": [],
        "writes": [],
        "created": [],
        "modified": [{"path": "src/codist/review_lenses.py",
                      "reason": "T01 把 delta 七字段比对改成先算失配字段再拒收点名，并在提示词里写清七字段逐字保留"},
                     {"path": "tests/test_review_lenses.py",
                      "reason": "T01 追加两条 delta 用例（点名拒收、七字段不变通过）"}],
    },
}

BLOCK = {
    "schema": "codist/drawing@7",
    "drawing_id": "DRW-0036",
    "revision": 1,
    "milestone": "M9",
    "title": "M9 修复：delta 复审契约可执行（REQ-174 / AC-200）",
    "prd": {"id": "PRD-0001", "rev": 43, "hash": PRD_HASH},
    "architecture": {
        "arch": {"arch_id": "ARCH-0001", "revision": 47, "hash": ARCH_HASH},
        "layers": LAYERS,
        "modules": MODULES,
        "forbidden_edges": [
            {"from": "domain", "to": "service", "reason": "纯函数层不得反向依赖编排层"},
            {"from": "domain", "to": "io", "reason": "纯函数层不得触碰文件系统"},
            {"from": "domain", "to": "cli", "reason": "纯函数层不得依赖入口"},
            {"from": "io", "to": "service", "reason": "存储层不得反向依赖编排层"},
            {"from": "io", "to": "cli", "reason": "存储层不得依赖入口"},
            {"from": "service", "to": "cli", "reason": "编排层不得依赖入口"},
        ],
        "ceilings": {"file_lines": 400, "method_lines": 150, "type_members": 24},
        "entrypoints": ENTRYPOINTS,
        "wiring": WIRING,
    },
    "handover": [{"module": "review_lenses", "to_drawing": "DRW-0036", "to_task": "T01", "capability_ref": CAP}],
    "entry": "T01",
    "scope": {"req_refs": ["REQ-174"], "ac_refs": ["AC-200"]},
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**", "ledger/**", "reviews/**", "run/supervisor/**",
        "src/codist/review.py", "src/codist/review_schema.py", "src/codist/review_report.py",
        "src/codist/review_debt.py", "src/codist/submit.py", "src/codist/supervisor_wake.py",
        "src/codist/channel_adapter.py", ".codist/agents.json",
        "tests/test_review_schema.py", "dispatch/**/dry-run.md",
    ],
    "tasks": [TASK],
}

HEADER = f"""# DRW-0036 M9 修复：delta 复审契约可执行（REQ-174 / AC-200）

> rev1（{AT[:10]}）：独立 repair 图，接在 `DRW-0031` 之后压栈。它只解一件事——
> `DRW-0031/T01` 第 6 轮修完评审的 P1 之后要跑第 2 轮 **delta 复审**，主通道连续 5 次产出完整结构化 JSON，
> 却每次都被 `review_lenses._delta` 拒收，原因一律是「旧未结 finding 被替换而不是核对」；
> 备通道固定 `E_FIELD_OUT_OF_RANGE`。于是「评审开发现 → 修 → 复审」这条收敛路径断掉，
> 每轮修复都只能重开新派发走 baseline（单轮成本翻倍）。
>
> 校验本身是对的（旧发现被模型改写才拒收），错的是**没把契约说清**：提示词只写「沿用 id 并填 recheck」，
> 没写七个字段必须逐字保留；拒收信息也不点名是哪个字段变了，让人无从下手。
>
> 不做的事：不放宽七字段比对；不动 `review.py`、`review_report.py`、`channel_adapter.py`、`.codist/agents.json`；
> 不改任何既有用例断言。

## 1. 范围

| 项 | 内容 |
|---|---|
| 里程碑 | M9（独立 repair 图；closed 后自动回到 `DRW-0031` rev3 的后续栈） |
| 需求 | `REQ-179`（未收敛轮计数与复审收敛） |
| 验收 | `AC-200` |
| PRD | `PRD-0001` rev43（`{PRD_HASH}`） |
| ARCH | `ARCH-0001` rev47（`{ARCH_HASH}`） |
| 任务 | `T01`（`kind=fix-only`，单任务） |
| 写集 | `src/codist/review_lenses.py`、`tests/test_review_lenses.py` |

## 2. 判据（要达成的性质）

1. **可诊断**：delta 复审拒收时，报错必须点名「哪几个字段变了」，不再只说「被替换」。
2. **契约可见**：下发给评审模型的 delta 提示词必须写清七个字段逐字保留、只许加 `recheck` 与改 `status`。
3. **强度不变**：七字段仍逐字比对，一个字段不同就拒收；正例（字段不变 + recheck）必须通过。
4. **不越界**：只改镜头模块与它的用例文件。

## 3. 行数

- `review_lenses.py` 现在 **398 行**，硬上限 400：改动必须极小（优先原地替换，不要新增整块代码）。
- 用例文件可在既有文件里追加，不许删除或改弱既有断言。

```codist-drawing
{json.dumps(BLOCK, ensure_ascii=False, indent=2)}
```
"""

DRY_RUN = f"""drawing_hash: __HASH__
at: {AT}
# 干跑结论：rev1 首次注册，单 fix-only 任务、2 个写集文件

## 为什么出这张图

`DRW-0031/T01` 第 6 轮：修完评审 P1 后跑第 2 轮 delta 复审，主通道 5 次产出完整 JSON 全被
`review_lenses._delta` 拒收（原因固定为「旧未结 finding 被替换而不是核对」），备通道固定
`E_FIELD_OUT_OF_RANGE`。收敛路径因此断掉，只能重开新派发走 baseline。
根因是提示词没写「七字段逐字保留」+ 拒收不点名失配字段；两处都在镜头模块，故单开这张图。

## 缺口清单

1. [P2] **`review_lenses.py` 属主是 `DRW-0024`（rev2）**：本图按 DEC-01 移交表在 `handover` 里接手 T01 写权。
2. [P2] **镜头模块只剩 2 行余量（398/400）**：改动要原地替换，不新增整块；不够就先腾，不许格式化压行。
3. [P2] **不放宽校验**：只改报错内容与提示词，七字段比对强度不变，正例必须通过。
4. [P3] **备通道 `E_FIELD_OUT_OF_RANGE` 不在本图范围**：留作单独跟进，本图只保证主通道能收敛。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：`handover` 一条 + 图头说明。 |
| 2 | 已闭环：写进 §3 与 `must_not`。 |
| 3 | 已闭环：写进 §2 第 3 条与 expected `X-03`。 |
| 4 | 已闭环：写进图头「不做的事」，不扩大到通道配置。 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务、2 个写集文件；没有新增 build 任务、没有改 scope/milestone、没有动 ADR/层/边/technology。
- `review.py`、`review_report.py`、`review_debt.py`、`submit.py`、`supervisor_wake.py`、`channel_adapter.py`、`.codist/agents.json` 都在禁改清单里。
- 判据只加「可诊断」与「契约可见」，不放宽：七字段逐字比对强度不变。
"""


def main() -> int:
    digest = drawing_hash(BLOCK)
    BLOCK["confirmation"] = {"by": "supervisor", "at": AT, "capability_ref": CAP, "drawing_hash": digest}
    body = HEADER.partition("```codist-drawing\n")[0] + "```codist-drawing\n" + json.dumps(
        BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    Path("drawings/DRW-0036.md").write_text(body, encoding="utf-8")
    Path("dispatch/DRW-0036").mkdir(parents=True, exist_ok=True)
    Path("dispatch/DRW-0036/dry-run.md").write_text(DRY_RUN.replace("__HASH__", digest), encoding="utf-8")
    print("drawing_hash", digest, "recomputed", drawing_hash(BLOCK), "bytes", len(body.encode("utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
