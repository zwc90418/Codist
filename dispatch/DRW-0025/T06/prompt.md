<!-- preflight: task=DRW-0025/T06 drawing=DRW-0025 stage=build write=src/codist/supervisor_budget.py,src/codist/supervisor.py,tests/test_supervisor_budget.py -->

# T06：`supervisor_budget`（软预算 `task_budget_s` 介入 + 值班熔断）

按 `drawings/DRW-0025.md`（rev1）的 **T06** 施工。上游 pin：PRD **rev40**、ARCH **rev39**（`72c2746c…`）。
T01–T05 已 `task.completed`（seq 429/432/435/438 + T05 本轮收口）；`task.activated` 见账本最新 `DRW-0025/T06`。
`py -X utf8 -m codist.next --json` 的 `target` 应为 `DRW-0025/T06`。

## 硬规矩

1. 只申请不自裁：说不清或要改白名单外文件 → `blocked.md`（`STATUS: blocked` + `PROPOSE:` + 理由）停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、
   `docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`docs/PROGRESS.md`、
   `src/codist/arch_ratchet.py`、`src/codist/closure_model.py`、`src/codist/portability.py`、
   `src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`。
3. 不写 Git、不写**仓库**账本（测试只在临时根造账本）、不跑 `drawing check --stage full`、不跑全量套件。
4. 先红后绿：`SoftBudget.test_kill_and_extend` 必须先真失败（`AssertionError`，非 `ImportError`），
   并把失败输出落 `dispatch/DRW-0025/T06/run/01-C-01-red.out`（供验收核验"红步骤历史证据"）。
5. **不新增错误码**（用现有 `E_SUPERVISOR_BUDGET_ACTION`；确需新码 → `blocked.md`）。
6. **自评审**：如果你这条通道能跑（`cmd /c codex --version` 退 0 或 `agy --version` 退 0），
   就在本进程内**同步**跑一次只读自评审（`cmd /c codex exec …` 或 `py -X utf8 scripts/review.py …`），
   报告落 `dispatch/DRW-0025/T06/codex-r1.md`；跑不起来就**不要**建 DSH 子会话、不要写 `report.md` 之前等它，
   直接在 `report.md` 写「自评审：由督导侧发起」。
7. **不要**建 DSH 子会话、不要起宿主后台异步任务、不要写 `run/inbox/*.done.json`。

## 交付（图里 T06 的 6 步）

1. `src/codist/supervisor_budget.py`（domain，≤400 行）：
   - 软水位判定复用 `worker_budget.budget_exceeded`（注入时钟），达 `task_budget_s` **严禁直接 kill**，
     只写介入唤醒包（附实时 `status.json` 与 `stream.log` 尾部）；
   - `supervisor intervene --action kill|extend --extra-seconds N`：`kill` 即刻回收进程树；
     `extend` 必须带**正整数** `--extra-seconds`，非法值 `E_FIELD_OUT_OF_RANGE`；延长后水位按新值重算；
   - 失联安全垫三态：只过宽限未到 `timeout_s`、只到 `timeout_s` 未过宽限 → **都不回收**；
     两者都满足且无人响应 → 才按失联兜底回收进程树。
2. 值班熔断：`max_duty_dispatches` 计数 + `on_breaker=pause|continue`：
   `pause` → 写简报后在途收尾、优雅暂停；`continue` → 写报留痕后重置计数继续。
3. `supervisor.py` 接入 `intervene` 子命令（≤400 行）。

## 自检（落 `dispatch/DRW-0025/T06/run/`）

6 条 `steps[].run.cmd` 逐字（`01..06`，其中 `01` 是红证据）、`07-targeted.out`
（`py -X utf8 -m unittest tests.test_supervisor_budget tests.test_supervisor_wake tests.test_supervisor_loop`）、
`08-arch-check.out`（`py -X utf8 -m codist.arch check arch/ARCH-0001.md`，允许 `W_ARCH_PLANNED_MATERIALIZED`）。

`report.md`（`STATUS: done`）必须列：六步证据 + sha256、「已知残留」、以及
「`task_budget_s` 达限时进程仍存活」的断言位置（AC-202/c2 的关键判据）。
