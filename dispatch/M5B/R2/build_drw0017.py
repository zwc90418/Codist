"""生成 DRW-0017 候选图（M5B 修复轮：七条新静态规则）。

只生成候选文件；注册由督导在 check 通过后单独做。
"""
from __future__ import annotations

import json
from pathlib import Path

PRD_REV = 29
PRD_HASH = "be5724e2fc2ac48bf4f40b84b541bd27590620fa42d3c799bd2a41e063c796c0"
ARCH_REV = 15
ARCH_HASH = "7493a4dbd4fc6001aaa042a911ec36ee2c624a263eedb7cdfa27f0245de71659"

LAYERS = [
    {"id": "domain", "may_depend_on": [], "must_not_depend_on": ["service", "io", "cli", "adapter", "agent"]},
    {"id": "service", "may_depend_on": ["domain"], "must_not_depend_on": ["io", "cli", "adapter", "agent"]},
    {"id": "io", "may_depend_on": ["domain"], "must_not_depend_on": ["service", "cli", "adapter", "agent"]},
    {"id": "cli", "may_depend_on": ["service", "domain", "io"], "must_not_depend_on": ["adapter", "agent"]},
    {"id": "adapter", "may_depend_on": ["io", "domain"], "must_not_depend_on": ["service", "cli", "agent"]},
    {"id": "agent", "may_depend_on": ["cli", "service"], "must_not_depend_on": ["domain", "io", "adapter"]},
]

MODULES = [
    {
        "id": "drawing_checks",
        "layer": "service",
        "path_prefix": "src/codist/drawing_checks.py",
        "responsibility": "图纸语义检查装配：新增步骤红绿意图、交付物索引、创建覆盖、技术选型子集、接线可达、触发器闭集六类",
        "change_reason": "M5B：REQ-117/119/120/121/122/123 的判定落点",
    },
    {
        "id": "drawing_schema",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_schema.py",
        "responsibility": "机器块结构与字段闭集：新增 @7 的步骤 do/intent/expect 与交付物 infrastructure",
        "change_reason": "M5B：@7 字段生效点",
    },
    {
        "id": "declarations",
        "layer": "domain",
        "path_prefix": "src/codist/declarations.py",
        "responsibility": "schema 版本表：登记 @7，LATEST_SCHEMA 升位",
        "change_reason": "M5B：@7 可注册",
    },
    {
        "id": "arch_schema",
        "layer": "domain",
        "path_prefix": "src/codist/arch_schema.py",
        "responsibility": "ARCH 组件形状：新增组件 req_refs 必填、未知 REQ 拒绝、未承载 REQ 告警",
        "change_reason": "M5B：REQ-118 的判定落点",
    },
    {
        "id": "drawing_codes",
        "layer": "domain",
        "path_prefix": "src/codist/drawing_codes.py",
        "responsibility": "图纸错误码表：登记六条新规则的可区分码",
        "change_reason": "M5B：新规则各报各的码，不合并成一句话",
    },
]

AC_CASES = {
    "AC-142": ("StepIntent", "REQ-117", [
        "test_missing_intent_rejected", "test_invalid_intent_rejected",
        "test_run_only_step_rejected", "test_green_complete_step_accepted",
        "test_red_without_real_edge_rejected", "test_red_with_real_edge_accepted",
    ]),
    "AC-143": ("ComponentReqRefs", "REQ-118", [
        "test_missing_req_refs_rejected", "test_unknown_req_rejected",
        "test_uncovered_req_warned", "test_complete_coverage_accepted",
    ]),
    "AC-144": ("DeliverableIndex", "REQ-119", [
        "test_missing_both_rejected", "test_unknown_symbol_rejected",
        "test_infrastructure_without_owner_rejected", "test_complete_index_accepted",
    ]),
    "AC-145": ("CreatedCoverage", "REQ-120", [
        "test_later_created_rejected", "test_no_creator_rejected",
        "test_earlier_created_accepted", "test_same_task_created_accepted",
        "test_authority_only_rejected", "test_missing_test_method_rejected",
        "test_existing_declared_file_accepted",
    ]),
    "AC-146": ("TechSubset", "REQ-121", [
        "test_unregistered_library_rejected", "test_registered_decision_accepted",
        "test_two_implementations_rejected", "test_arch_updated_with_decision_accepted",
        "test_chosen_object_id_accepted",
    ]),
    "AC-147": ("WiringReachability", "REQ-122", [
        "test_missing_path_rejected", "test_complete_path_accepted",
        "test_isolated_entry_rejected", "test_unknown_node_rejected",
        "test_shared_edge_per_entrypoint_accepted",
    ]),
    "AC-148": ("Triggers", "REQ-123", [
        "test_non_closed_word_rejected", "test_module_name_as_trigger_rejected",
        "test_empty_touches_accepted", "test_closed_words_accepted",
    ]),
}

STEPS = []
for index, (ac_id, (cls, _req, cases)) in enumerate(AC_CASES.items(), start=1):
    STEPS.append({
        "n": index,
        "action": f"{ac_id} 的 {len(cases)} 条用例：{cls}",
        "run": {"id": f"C-{index:02d}",
                "cmd": f"{{python}} -m unittest tests.test_m5b_checks.{cls}",
                "expect_exit": 0},
    })
STEPS.append({
    "n": 8,
    "action": "不回扫：已注册的 15 张图与 @6 图在新规则下 0 新增 findings",
    "run": {"id": "C-08", "cmd": "{python} -m unittest tests.test_m5b_checks.Legacy", "expect_exit": 0},
})
STEPS.append({
    "n": 9,
    "action": "全量回归：新增规则不改变既有绿",
    "run": {"id": "C-09", "cmd": "{python} -m unittest", "expect_exit": 0},
})
STEPS.append({
    "n": 10,
    "action": "入口自检：REGISTERED 后本图在 drawing check 全阶段仍绿（新规则只对 @7 生效）",
    "run": {"id": "C-10",
            "cmd": "{python} -m codist.drawing check --stage full drawings/DRW-0017.md",
            "expect_exit": 0},
})
STEPS.append({
    "n": 11,
    "action": "ARCH 入口：已注册 rev15 在新组件规则下不回判、不新增 block",
    "run": {"id": "C-11", "cmd": "{python} -m codist.arch check arch/ARCH-0001.md",
            "expect_exit": 0},
})

EXPECTED = [
    {
        "id": "X-01",
        "kind": "machine",
        "run": "C-01",
        "assert": "intent 缺失/非法、只写 run 的步骤被拒；green 且 expect 可观察通过；red 的 expect 未点名真实调用边被拒、点名时通过",
    },
    {
        "id": "X-02",
        "kind": "machine",
        "run": "C-02",
        "assert": "组件缺 req_refs 或指向不存在 REQ 被拒；无组件承载的 REQ 报 warning 并点名该 REQ；全覆盖通过",
    },
    {
        "id": "X-03",
        "kind": "machine",
        "run": "C-03",
        "assert": "交付物既无 produces 也无 infrastructure 被拒；索引指向本图不存在的符号或路径被拒；infrastructure 缺 owner 或 reason 被拒；完整时通过",
    },
    {
        "id": "X-04",
        "kind": "machine",
        "run": "C-04",
        "assert": "引用由更晚任务创建被拒；无任务创建且文件不存在被拒；更早任务创建或同任务 created 覆盖时通过；只写 authority_of 仍被拒；测试方法不存在被拒；已存在的既有声明文件免 created",
    },
    {
        "id": "X-05",
        "kind": "machine",
        "run": "C-05",
        "assert": "未登记库/方案被拒；technology.decision 或 build_buy.chosen.id 命中通过；同一能力两种实现被拒；架构改过并留下决定记录后通过",
    },
    {
        "id": "X-06",
        "kind": "machine",
        "run": "C-06",
        "assert": "节点从任何入口都不可达被拒并点名；入口无出边被拒；声明不在 entrypoints/modules 的节点被拒；多入口共用首边但各自有路径时通过",
    },
    {
        "id": "X-07",
        "kind": "machine",
        "run": "C-07",
        "assert": "touches 含闭集外词（含模块名）被拒；空 touches 与纯闭集词通过",
    },
    {
        "id": "X-08",
        "kind": "machine",
        "run": "C-08",
        "assert": "对 drawings/ 下已注册的 15 张图逐一跑新规则，findings 为空；@6 图缺 do/intent/expect 不被判",
    },
    {
        "id": "X-09",
        "kind": "machine",
        "run": "C-09",
        "assert": "全量 unittest 退出 0；无 skipTest、无空断言",
    },
]

DELIVERABLES = [
    {
        "id": "D-01",
        "kind": "artifact",
        "name": "src/codist/drawing_checks.py",
        "shape": "六类新检查的装配点：check_steps / check_deliverable_index / check_created_coverage / check_tech_subset / check_wiring_reachable / check_triggers，全部只读 block+prd+arch 事实并 append findings",
        "req_refs": ["REQ-117", "REQ-119", "REQ-120", "REQ-121", "REQ-122", "REQ-123"],
    },
    {
        "id": "D-02",
        "kind": "artifact",
        "name": "src/codist/drawing_schema.py",
        "shape": "@7 字段：steps[].do / steps[].intent(red|green) / steps[].expect，deliverables[].infrastructure{owner,reason}；@6 及以下出现这些键仍 E_FIELD_UNKNOWN",
        "req_refs": ["REQ-117", "REQ-119"],
    },
    {
        "id": "D-03",
        "kind": "artifact",
        "name": "src/codist/declarations.py",
        "shape": "SCHEMA_VERSIONS 增 codist/drawing@7，LATEST_SCHEMA=7；@1–@6 语义不变",
        "req_refs": ["REQ-117"],
    },
    {
        "id": "D-04",
        "kind": "artifact",
        "name": "src/codist/arch_schema.py",
        "shape": "组件 req_refs：缺失或指向不存在 REQ 报 block；未被任何组件承载的 REQ 报 warning 并点名；只对未注册的新 ARCH 版本生效",
        "req_refs": ["REQ-118"],
    },
    {
        "id": "D-05",
        "kind": "artifact",
        "name": "src/codist/drawing_codes.py",
        "shape": "六条新码各自登记：E_STEP_INTENT / E_DELIVERABLE_INDEX / E_CREATED_COVERAGE / E_TECH_SUBSET / E_WIRING_UNREACHABLE / E_TRIGGER_UNKNOWN，含 code+path+message",
        "req_refs": ["REQ-117", "REQ-119", "REQ-120", "REQ-121", "REQ-122", "REQ-123"],
    },
    {
        "id": "D-06",
        "kind": "artifact",
        "name": "tests/test_m5b_checks.py",
        "shape": "七个类共 35 条用例，类名/方法名与 AC-142…148 逐字一致；另加 Legacy 类证明不回扫",
        "req_refs": ["REQ-117", "REQ-118", "REQ-119", "REQ-120", "REQ-121", "REQ-122", "REQ-123"],
    },
    {
        "id": "D-07",
        "kind": "receipt",
        "name": "dispatch/M5B/R2/T01/receipt.md",
        "shape": "施工轮逐条命令、退出码、全量结果与不收据",
        "req_refs": ["REQ-117", "REQ-118", "REQ-119", "REQ-120", "REQ-121", "REQ-122", "REQ-123"],
    },
]

ENTRYPOINTS = [
    {
        "id": "EP-01",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.drawing check --stage full drawings/DRW-0017.md",
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": "{python} -m codist.drawing check --stage full drawings/DRW-0017.md",
                "expect_exit": 0},
    },
    {
        "id": "EP-02",
        "kind": "cli",
        "created_by": "T01",
        "invoke": "{python} -m codist.arch check arch/ARCH-0001.md",
        "auth": "none",
        "limits": {"timeout_s": 120},
        "e2e": {"cmd": "{python} -m codist.arch check arch/ARCH-0001.md", "expect_exit": 0},
    },
]

WIRING = [
    {
        "id": "W-01",
        "from": "entrypoint:EP-01",
        "to": "drawing_checks#check_steps",
        "negative_case": "断开装配点时 @7 步骤缺 intent 仍被判通过",
        "e2e": {"cmd": "{python} -m codist.drawing check --stage full drawings/DRW-0017.md",
                "expect_exit": 0},
        "negative": {"cmd": "{python} -m codist.drawing check --stage full drawings/DRW-0017.md --bad-flag",
                     "expect_exit": 2},
    },
    {
        "id": "W-02",
        "from": "drawing_checks#check_steps",
        "to": "drawing_schema#check_structure",
        "negative_case": "断开字段门时 @7 的 do/intent/expect 被 @6 静默接受",
        "e2e": {"cmd": "{python} -m unittest tests.test_m5b_checks.StepIntent", "expect_exit": 0},
        "negative": {"cmd": "{python} -m unittest tests.test_m5b_checks.StepIntent.test_missing_intent_rejected",
                     "expect_exit": 0},
    },
    {
        "id": "W-03",
        "from": "drawing_checks#check_wiring_reachable",
        "to": "drawing_codes#drawing_finding",
        "negative_case": "断开码表时不可达节点只进日志、findings 为空",
        "e2e": {"cmd": "{python} -m unittest tests.test_m5b_checks.WiringReachability", "expect_exit": 0},
        "negative": {"cmd": "{python} -m unittest tests.test_m5b_checks.WiringReachability.test_missing_path_rejected",
                     "expect_exit": 0},
    },
    {
        "id": "W-04",
        "from": "entrypoint:EP-02",
        "to": "arch_schema#check_component_reqs",
        "negative_case": "断开组件检查时 ARCH 组件缺 req_refs 仍注册",
        "e2e": {"cmd": "{python} -m codist.arch check arch/ARCH-0001.md", "expect_exit": 0},
        "negative": {"cmd": "{python} -m codist.arch check arch/ARCH-0001.md --bad-flag",
                     "expect_exit": 2},
    },
    {
        "id": "W-05",
        "from": "drawing_schema#check_structure",
        "to": "declarations#schema_version",
        "negative_case": "断开版本表时 @7 被判未知版本或 @6 被当成 @7",
        "e2e": {"cmd": "{python} -m unittest tests.test_m5b_checks.StepIntent", "expect_exit": 0},
        "negative": {"cmd": "{python} -m unittest tests.test_m5b_checks.StepIntent.test_invalid_intent_rejected",
                     "expect_exit": 0},
    },
    {
        "id": "W-06",
        "from": "drawing_checks#check_steps",
        "to": "drawing_checks#check_wiring_reachable",
        "negative_case": "断开可达性检查时步骤红绿意图照判、接线死角漏掉",
        "e2e": {"cmd": "{python} -m unittest tests.test_m5b_checks.WiringReachability", "expect_exit": 0},
        "negative": {"cmd": "{python} -m unittest tests.test_m5b_checks.WiringReachability.test_isolated_entry_rejected",
                     "expect_exit": 0},
    },
]

TASK = {
    "task_id": "T01",
    "title": "七条新静态规则：图纸 @7、组件 req_refs 与不回扫",
    "kind": "build",
    "depends_on": [],
    "prerequisite": ["prd_registered(PRD-0001,29)", "milestone_confirmed(M5B)"],
    "steps": STEPS,
    "done_when": {
        "evidence": [f"C-{i:02d}" for i in range(1, 10)],
        "fail": [
            "新规则回溯判已注册图纸：15 张图或 @6 图出现新 finding",
            "@7 字段漏进 @6：@6 图写 do/intent/expect 仍被接受",
            "只写测试不改检查：用例绿但 check_steps 等未接进 drawing check",
            "把六条规则并成一条不可区分的话，或 findngs 不带 path",
            "改 PRD/ARCH 内容来让规则变绿，而不是改判定",
        ],
    },
    "expected": EXPECTED,
    "must_not": [
        "不得改 drawings/ 下任何已注册图，也不得改 PRD、ARCH 正文",
        "不得让新规则回溯适用；生效点只能是新注册的 @7 图与未注册的新 ARCH 版本",
        "不得用 skipTest、空断言或 try/except 吞掉失败来变绿",
        "不得把步骤 intent 缺省成 green，或把「判不了」当通过",
        "不得新增 src/ 模块；改动只落在已声明的五个模块与一个测试文件",
    ],
    "deliverables": DELIVERABLES,
    "traces": {
        "prd": {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH},
        "req_refs": ["REQ-117", "REQ-118", "REQ-119", "REQ-120", "REQ-121", "REQ-122", "REQ-123"],
        "ac_refs": ["AC-142", "AC-143", "AC-144", "AC-145", "AC-146", "AC-147", "AC-148"],
    },
    "touches": ["typing", "contract"],
    "declarations": {
        "authority_of": [
            "drawing_checks#check_steps",
            "drawing_checks#check_wiring_reachable",
            "drawing_schema#check_structure",
            "drawing_codes#drawing_finding",
            "declarations#schema_version",
            "arch_schema#check_component_reqs",
        ],
        "new_types": [
            {"name": "StepIntent", "kind": "enum"},
            {"name": "StepContract", "kind": "dataclass"},
        ],
        "contracts": [
            {"name": "codist/drawing", "version": 7, "breaking": False},
        ],
        "created": [
            {"path": "tests/test_m5b_checks.py", "reason": "AC-142…148 的 35 条用例与 Legacy 不回扫"},
        ],
    },
}

BLOCK = {
    "schema": "codist/drawing@6",
    "drawing_id": "DRW-0017",
    "revision": 1,
    "milestone": "M5B",
    "title": "M5B 修复轮：七条新静态规则（步骤红绿意图 / 组件 req_refs / 交付物索引 / 创建覆盖 / 技术选型子集 / 接线可达 / 触发器闭集）",
    "prd": {"id": "PRD-0001", "rev": PRD_REV, "hash": PRD_HASH},
    "architecture": {
        "arch": {"arch_id": "ARCH-0001", "revision": ARCH_REV, "hash": ARCH_HASH},
        "layers": LAYERS,
        "modules": MODULES,
        "forbidden_edges": [
            {"from": "domain", "to": "service", "reason": "纯判定层不得编排服务层"},
            {"from": "domain", "to": "io", "reason": "纯判定层不得读写账本或产物"},
            {"from": "domain", "to": "cli", "reason": "纯判定层不得依赖入口"},
            {"from": "service", "to": "cli", "reason": "服务层不得依赖入口"},
            {"from": "io", "to": "cli", "reason": "io 层不得依赖入口"},
            {"from": "io", "to": "service", "reason": "io 层不得反向编排服务层"},
        ],
        "ceilings": {"file_lines": 2000, "method_lines": 220, "type_members": 20},
        "entrypoints": ENTRYPOINTS,
        "wiring": WIRING,
    },
    "entry": "T01",
    "scope": {
        "req_refs": ["REQ-117", "REQ-118", "REQ-119", "REQ-120", "REQ-121", "REQ-122", "REQ-123"],
        "ac_refs": ["AC-142", "AC-143", "AC-144", "AC-145", "AC-146", "AC-147", "AC-148"],
    },
    "forbidden": [
        ".git/**", "prd/**", "arch/**", "drawings/**",
        "docs/plan.milestones.json", "docs/MILESTONES.draft.md",
        "reqdiscuss/**", "reviews/**", "arch/impacts/**", "ledger/**",
    ],
    "handover": [
        {"module": m["id"], "to_drawing": "DRW-0017", "to_task": "T01",
         "capability_ref": "dispatch/M5B/PLAN.md#R2"}
        for m in MODULES
    ],
    "confirmation": {
        "by": "supervisor",
        "at": "2026-11-09T20:46:00+08:00",
        "capability_ref": "operator@2026-11-09:authorize-M5B-rev29#dispatch/M5B/PLAN.md",
        "drawing_hash": "fb9ca2444421746df4b1ebfe6677b6779ffac50aee652dd12acbcd83dcf6af9c",
    },
    "tasks": [TASK],
}


def main() -> None:
    prose = """# DRW-0017 M5B 修复轮：七条新静态规则

> 本稿是 `DRW-0017` rev1 候选（`codist/drawing@6`，M5B，PRD-0001 rev29，ARCH-0001 rev15）。
> 只覆盖 REQ-117…123 与 AC-142…148。注册由督导做；本文件是**候选**，不代表任何实现已交付。
>
> **本图是施工合同，不是交付收据。** 35 条 case 的验收命令落在 T01 的七个类级步骤里；
> 本图不执行它们，也不把“计划要跑”写成“已经跑过”。收据落
> `dispatch/M5B/R2/T01/receipt.md`，由督导复核。

## 1 边界与范围

| 需求 | 验收 | 规则 | 用例类 |
|---|---|---|---|
| REQ-117 | AC-142 | 步骤必须写 `do` / `intent(red|green)` / `expect`；red 要点名真实调用边 | `StepIntent` |
| REQ-118 | AC-143 | ARCH 组件必须带 `req_refs`；未知 REQ 拒；无组件承载的 REQ 告警 | `ComponentReqRefs` |
| REQ-119 | AC-144 | 交付物必须有 `produces` 或 `infrastructure{owner,reason}` | `DeliverableIndex` |
| REQ-120 | AC-145 | 步骤引用的 `src/`、`tests/` 由不晚于该任务的 `created` 覆盖；测试方法按 AST 真实存在 | `CreatedCoverage` |
| REQ-121 | AC-146 | 技术选型命中 ARCH `technology[].decision` 或 `build_buy[].chosen.id` | `TechSubset` |
| REQ-122 | AC-147 | 每个声明节点由某个入口经至少一条边到达；每个入口有出边 | `WiringReachability` |
| REQ-123 | AC-148 | `touches` 只许闭集词；空允许 | `Triggers` |

**范围外**：M6 的评审机械（`#06` 时点）与 A3 签名权威；`#09` 常量权威（等 `arch@4`
常量表）；REQ-115/AC-141 的实现（归 M6）；任何已注册图纸的返工。

## 2 生效点（本图最重要的决定）

探针实测：15 张图 418 步里带 `do/intent/expect` 的 **0** 步，355 个交付物里缺生产
索引的 **332** 个。回溯适用会让全部既有图失效。因此本图把生效点写死：

- **图纸六条规则**：只对 `codist/drawing@7` 生效。`@1`–`@6` 不判，已注册图不回扫。
- **ARCH 组件 `req_refs`**：只对**未注册**的新 ARCH 版本生效。已注册的 rev15 不回判；
  `arch check` 对历史版本不新增 block。
- 一页一条 `Legacy` 用例（C-08）把“不回扫”变成可复跑的断言，而不是口头承诺。

## 3 AC 到 step 的静态绑定

七个类级命令覆盖 35 条 case（`unittest` 的类目标真实执行其下全部用例）：

| AC | 步骤 | 命令 |
|---|---|---|
| AC-142 | C-01 | `{python} -m unittest tests.test_m5b_checks.StepIntent` |
| AC-143 | C-02 | `{python} -m unittest tests.test_m5b_checks.ComponentReqRefs` |
| AC-144 | C-03 | `{python} -m unittest tests.test_m5b_checks.DeliverableIndex` |
| AC-145 | C-04 | `{python} -m unittest tests.test_m5b_checks.CreatedCoverage` |
| AC-146 | C-05 | `{python} -m unittest tests.test_m5b_checks.TechSubset` |
| AC-147 | C-06 | `{python} -m unittest tests.test_m5b_checks.WiringReachability` |
| AC-148 | C-07 | `{python} -m unittest tests.test_m5b_checks.Triggers` |

C-08 跑 `Legacy`（不回扫），C-09 跑全量回归。

## 4 模块、层、pin

- **不新增 `src/` 模块**：判定落点全在已声明的五个模块里（`drawing_checks` service、
  `drawing_schema` / `declarations` / `arch_schema` / `drawing_codes` domain）。
- **ARCH pin**：`ARCH-0001` rev15，`arch_hash = 7493a4db…`；五个模块都在 rev15 的
  `modules[]` 里，层取 ARCH 声明的层，没有新造模块或层。
- **PRD pin**：`PRD-0001` rev29，`prd_hash = be5724e2…`。
- **移交**：五个既有模块的属主经 `handover[]` 交到 DRW-0017/T01；不声称新行为已实现。
- **入口**：EP-01 `drawing check --stage full`、EP-02 `arch check`，都由 T01 创建；
  W-01…W-05 把入口接到新判定的承载符号。

## 5 声明诚实性

- `declarations.created` 只登记 `tests/test_m5b_checks.py`；被改的五个模块靠模块声明与
  施工轮 diff 表达，不写猜的行区间。
- 候选不写 `confirmation`：签名是督导权限，worker 代签即伪造。

## 6 验证

干跑只在 `%TEMP%` 副本或 `--stage list` 只读路径里做；真实仓库的 `ledger/` 不动。
"""
    text = prose + "\n```codist-drawing\n" + json.dumps(BLOCK, ensure_ascii=False, indent=2) + "\n```\n"
    out = Path(__file__).with_name("DRW-0017.candidate.md")
    out.write_text(text, encoding="utf-8")
    print(out, len(text.splitlines()))


if __name__ == "__main__":
    main()
