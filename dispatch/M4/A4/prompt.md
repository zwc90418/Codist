# A4 施工派工：M4 图纸（设计链架构门，1 张，`@6` pin ARCH rev4）

> 你是**施工会话**（worker），不是督导。仓库根 `F:\codist`，分支 `main`。
> **开工前置**：`arch/ARCH-0001.md` 已是 rev4 且 `py -3 -m codist.arch check arch/ARCH-0001.md` = 0；
> `docs/plan.milestones.json` 已是 `codist/plan-milestones@2`（plan rev10）。任一不满足 → 停下写
> `dispatch/M4/A4/blocked.md`，不要自己注册。
> 本轮产物：**一张 M4 图纸候选** `dispatch/M4/A4/DRW-0014.candidate.md`（`codist/drawing@6`），
> 覆盖 REQ-72 + REQ-91…101（12 条）与 AC-91 + AC-110…125（17 条）；注册由督导做。
> 评审：codex 只读（`gpt-6-astra` / `high`），到 `P0=0 / P1=0`。

## 0 硬边界

1. **不写真实账本、不提交 Git、不改已注册产物**（`prd/**`、`drawings/**`、`arch/**`、`docs/plan.milestones.json`、`docs/MILESTONES.draft.md`）。
2. 图纸只落**候选**：`dispatch/M4/A4/DRW-0014.candidate.md`；不要写 `drawings/DRW-0014.md`。
3. 允许新增/修改：`tests/test_artifact_review.py`（AC-91 的 verify 目标，若不存在）、`dispatch/M4/A4/**`；**不要改** A2 已交付的 `src/**` 与其它测试（图纸只是合同，不是施工）。
4. 不碰 `tests/fixtures/{close-cycle,amend-cycle,scope-change}`；不跑 `closure check`。
5. `$env:PYTHONPATH=(Resolve-Path .).Path + '\src'`；`py -3`；全量 `py -3 -m unittest discover -s tests -t .`。
6. 失败/无法合规声明 → `blocked.md` 说清（对象/规则/需要什么决定），不要造假声明。

## 1 事实与输入

- PRD `PRD-0001` rev19（`8cca728b…`，101 REQ / 125 AC），M4 REQ = REQ-72、91–101；M4 AC = AC-91、110–125。
- ARCH `ARCH-0001` rev4（`@3`，pin PRD rev19，hash 以 `arch.registered` 事件为准；候选文件 hash 曾是 `14a5004f…`，以注册后为准）。
- 计划 `plan rev10`（`@2`，`arch{ARCH-0001,4,hash}` + `scale_hint`）；M4 的 REQ 归属见 `requirement_milestone`。
- A2 已交付：`arch@3`/`plan-milestones@2`/`impact@1`/`placeholder@1` 的代码、16 个 AC 测试模块、影响面/占位/债务记录。
- 13 张已注册图（12 + 待注册的这张）里，6 张 `@6` 钉 rev3；本图是第一张钉 rev4 的 `@6` 图。
- 图纸样例与格式：`drawings/DRW-0013.md`（M3，`@6`，7 任务）；`drawings/DRW-0004.md`（`@5`）；`docs/DRAWING-CODES.md`。

## 2 图纸结构（必须）

- `schema: codist/drawing@6`、`revision: 1`、`milestone: "M4"`。
- `prd{id,rev:19,hash}`、`architecture.arch{arch_id:"ARCH-0001",revision:4,hash:<注册值>}`。
- `scope.req_refs` = 12 条 M4 REQ；`scope.ac_refs` = 17 条 M4 AC。
- `architecture.modules[]`：本图任务涉及的全部**源码模块**（A2 新增 5 个 + 改动的 15 个里实际涉及的），
  `component`/`layer` 必须属于 ARCH rev4；不要求逐任务重复。
- `confirmation{by:"supervisor", at:<带时区>, capability_ref:"operator@2026-11-06T00:35+08:00:authorize-M4-close#delegate-sign", reason:"operator 授权 M4 收口代签"}`。
- `tasks[]` 8 个（见 §3），每个都有 `task_id/title/kind/depends_on/prerequisite/touches/traces/deliverables/steps/expected/done_when/must_not/declarations`。

## 3 任务切分（建议，可微调；AC 必须全覆盖、不重复认领）

| 任务 | kind | 覆盖 AC | 主要交付物（已存在或 A5 补） | 关键命令（steps/expected） |
|---|---|---|---|---|
| T01 ARCH 契约：签字、回滚、内容快照 | baseline | AC-114/115/116 | `src/codist/arch_schema.py`、`arch_snapshot.py`、`arch.py`；`tests/test_arch_confirmation.py`、`test_arch_rollback.py`、`test_arch_snapshot.py` | `unittest tests.test_arch_confirmation`、`test_arch_rollback`、`test_arch_snapshot`；`arch rebuild` 正/反例 |
| T02 技术选型、造/买、层声明 | baseline | AC-111/112/113 | `arch_model.py`、`arch_layers.py`；`test_arch_selection.py`、`test_arch_build_buy.py`、`test_arch_layers_declared.py` | 三个测试；`arch check dispatch/M4/A2/ARCH-0001.rev4.md`（只读复证） |
| T03 里程碑 ARCH 门与规模提示 | baseline | AC-110/121 | `milestones.py`、`plan_model.py`；`test_milestone_arch_gate.py`、`test_milestone_scale.py` | 两个测试；`milestones check`；`plan --check` |
| T04 影响面记录与确定性 diff | baseline | AC-117/118 | `arch_impact.py`、`impact.py`；`test_arch_impact.py`、`test_arch_impact_diff.py` | 两个测试；`impact status` |
| T05 影响面处置、四通道、复验债务与四个阻塞点 | baseline | AC-119/120 | `arch_impact.py`、`drawing_arch_pin.py`、`dispatch.py`、`closure.py`；`test_arch_impact_gate.py`、`test_arch_unblock.py`、`test_impact_matrix.py` | 三个测试；`impact status`；`review_debt check` |
| T06 评审占位、历史债务、制品评审（REQ-72） | build | AC-91/122/123 | `review_placeholder.py`、`review_debt.py`、`prd.py`；`test_review_placeholder.py`、`test_review_debt.py`、`tests/test_artifact_review.py`（**A5 创建，若缺失**） | 三个测试；`review_placeholder show`（只读）；`review_debt check` |
| T07 契约版本化、码表与矩阵 | baseline | AC-124/125 | `arch_schema.py`、`ledger_core.py`、`drawing_codes.py`；`test_arch_schema_versions.py`、`test_impact_matrix.py` | 两个测试；`drawing check --stage list` |
| T08 集成门禁与离线复跑 | integration | 无独占 AC（覆盖性收口） | `dispatch/DRW-0014/T08/receipt.md`（A5 写） | `arch check`、`milestones check`、`plan --check`、`prd_revision scan`、`claims check --strict`、`sources check`、`ledger verify --full`、12+1 图 `--stage list` |

- `traces.req_refs` 逐任务映射；`traces.ac_refs` 只放本任务实际证明的 AC（AC-91 归 T06）。
- `expected[].kind=machine` 的 `run` 必须指向会断言内容的步骤（`unittest` 或 `codist.*` 子命令；`--help`/裸模块会被 `#39` 挡）。
- `done_when.evidence` 列出全部 X-xx；`must_not` 写清“不得用旧图/旧 revision 冒充”“不得把 A2 已有文件声称为本任务 created”。

## 4 声明诚实性（本轮最容易翻车的地方）

A2 已经交付了代码与测试，本图是**后补合同**。因此：

- 已存在的文件用 `declarations.materialized`（或 `baseline` 允许的等价类）声明，reason 写“A2 已交付，本任务以 baseline 复核”；**不要**写 `created` 或 `modified` 来假装本图/本任务改过它。
- 本任务真正新建的只有：`dispatch/DRW-0014/T0x/receipt.md`（A5）与 `tests/test_artifact_review.py`（若 A5 创建）。
- 如果图纸校验器不接受“baseline + materialized 的既有文件”，**停下来报 blocked**，不要改判据、不要伪造成 created。
- 在图纸正文的 rev1 说明里如实写：“本图是 M4.2 已交付实现的追溯合同；任务以 baseline 复核，收据由 A5 生成”。

## 5 干跑与注册前验证（在临时副本里做，不写真实账本）

```text
$tmp = Join-Path $env:TEMP ("m4a4-" + [guid]::NewGuid())
robocopy . $tmp /E /XD .git __pycache__ /XF *.lock | Out-Null
Copy-Item dispatch/M4/A4/DRW-0014.candidate.md $tmp/drawings/DRW-0014.md -Force
Push-Location $tmp; $env:PYTHONPATH="$tmp\src"
py -3 -m codist.drawing check --stage list drawings/DRW-0014.md
py -3 -m codist.drawing check --stage full drawings/DRW-0014.md   # 副本里注册，写 drawing.validated
Pop-Location
```

要求：

1. `--stage list` 与 `--stage full` 在副本里都 0；注册后副本账本 173（172 + 本图）。
2. 12 张旧图 `--stage list` 仍全 0（新图不改变旧图）。
3. 图纸 hash、`drawing.validated` seq 记进 report；真实账本仍 172。
4. 若 `--stage full` 报声明/覆盖/入口类 finding：按规则修图纸，**不要**改 `src/**` 或放宽检查器。

## 6 codex 评审

- 写 `dispatch/M4/A4/codex-task.md`：重点判（①17 条 AC 是否逐条真实认领、无一条靠“其他测试顺带”；②12 条 REQ 全覆盖；③baseline 声明是否诚实、有没有把 A2 的交付伪造成本图 created；④`expected` 是否是内容断言；⑤pin/module/layer 是否 ARCH rev4 子集；⑥T08 的集成命令是否真跑）。
- 命令：
  ```text
  Get-Content dispatch/M4/A4/codex-task.md -Raw -Encoding UTF8 |
    codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M4/A4/codex.md -
  ```
- codex 可能 20+ 分钟；**输出文件更新前不要写 DONE**。到 `P0=0 / P1=0`；P2 逐条处置。

## 7 交付物

| # | 交付物 | 验收 |
|---|---|---|
| 1 | `dispatch/M4/A4/DRW-0014.candidate.md` | `--stage list` 0；副本 `--stage full` 0 |
| 2 | `tests/test_artifact_review.py`（若缺失） | AC-91 的正/反例；`unittest` 0 |
| 3 | `dispatch/M4/A4/logs/*.txt` | 干跑命令 + 退出码 + 副本账本 173 + 真实 172 |
| 4 | `dispatch/M4/A4/codex-task.md` / `codex.md`（+轮次） | P0=0/P1=0 |
| 5 | `dispatch/M4/A4/report.md` / `DONE.md` | 督导可逐条复跑；明确未写真实账本/未提交 |

## 8 明确不做

- 不注册（督导做）、不改 A2 的 `src/**`、不改已注册图/PRD/ARCH/计划。
- 不写 `docs/closure/M4.json`（`closure confirm` 生成）。
- 不做 M5 评审机器化；不新增 DSH 发送。
