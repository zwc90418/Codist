<!-- preflight: task=DRW-0025/T05 drawing=DRW-0025 stage=build write=src/codist/supervisor_wake.py,src/codist/supervisor.py,src/codist/supervisor_loop.py,tests/test_supervisor_wake.py,src/codist/review_reuse.py -->

# T05：`supervisor_wake`（终态信箱分流 + wake_packet + wait/DSH Push + 假死自愈）

按 `drawings/DRW-0025.md`（rev1）的 **T05** 施工。上游 pin：PRD **rev40**、ARCH **rev38**（`6bb6bd13…`）。
T01–T04 已 `task.completed`（seq 429/432/435/438）；`task.activated` **seq 439**。
`py -X utf8 -m codist.next --json` 的 `target` 应为 `DRW-0025/T05`。

## 硬规矩

1. 只申请不自裁：说不清或要改白名单外文件 → `blocked.md`（`STATUS: blocked` + `PROPOSE:` + 理由）停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、
   `docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、`docs/PROGRESS.md`、
   `src/codist/arch_ratchet.py`、`src/codist/closure_model.py`、`src/codist/portability.py`。
3. 不写 Git、不写**仓库**账本（测试只在临时根造账本）、不跑 `drawing check --stage full`、不跑全量套件。
4. 先红后绿：`DirectDispatch.test_ready_to_accept_without_supervisor` 必须是真失败（`AssertionError`）。
5. 不新增错误码（用现有 `E_SUPERVISOR_WAKE_INVALID`；确需新码 → `blocked.md`）。
6. **自评审由督导侧发起**（`scripts/review.py`，gpt-6.2-astra read-only）；你不要起 codex，也不要写 `report.md`
   之前等评审——本轮直接把 `report.md` 写成 `STATUS: done`，评审由督导跑并回灌。

## 交付（图里 T05 的 6 步）

1. `src/codist/supervisor_wake.py`（service，≤400 行）接入 `supervisor_loop` tick：消费 `run/inbox/*.done.json`，
   核验门禁/提交门/禁写集后**直接推进** `completed → reviewing → accepted`（轮内复用 `@2` 报告，**不新增评审通道调用**、
   **0 次督导 Agent 调用**）；`task_guidance` 增量拼装。
2. 异常分流 + 双栈唤醒：`argue_pending` / `propose_pending` / `max_rounds_reached` / 软预算 / 返工 /
   风险 `note(affects_current=true)` / `stage=close` → 写 `wake_packet.json` 并暂停；Pull（`supervisor wait`，零 Token）
   与 Push（仅 DSH）双栈；Push 失败不阻塞循环，退回 Pull 并在 `ops.jsonl` 留痕；非 DSH 宿主不尝试 Push。
3. 假死自愈：复用 `worker_budget.stall_exceeded` 与 `process_tree` 回收；超 `stall_timeout_s`（默认 300s）回收进程树、
   冷却当前通道组并按 `agents.json` 组优先级切下一组，`stall_timeout_s` 只影响自愈，不扣业务轮次。
4. tick 内**单动作链**：一个 tick 只推进首个合法动作；验收与派工分 tick 依序；保留首次进入 `reviewing` 的那次评审。

## 自检（落 `dispatch/DRW-0025/T05/run/`）

6 条 `steps[].run.cmd` 逐字（`01..06`）、`07-targeted.out`
（`py -X utf8 -m unittest tests.test_supervisor_wake tests.test_supervisor_loop tests.test_supervisor_queue tests.test_supervisor_budget`）、
`08-arch-check.out`（`py -X utf8 -m codist.arch check arch/ARCH-0001.md`，允许 `W_ARCH_PLANNED_MATERIALIZED`）。

**注意**：本机 `py` 在 worker 沙箱里可能不可用，用 `python`（3.12）等价执行，并在 `report.md` 注明。
`report.md` 必须列：六步各一条证据 + sha256、以及「未做/已知残留」。
