# 裁定 R1：T06 写集扩到 `src/codist/supervisor_wake.py`（`channel_adapter.py` 不动）

你的 `blocked.md` 成立：三项 P1 都是**同一张图内两个任务互相矛盾**——T06 承诺 `intervene extend`，而 T05 的常驻循环仍按固定的 `code` 水位判软预算，延长后下一 tick 又暂停。这是 T06 自己承诺的语义没落地，不是 M9b 的接线。

## 授权（只加一个文件）

**新增写权**：`src/codist/supervisor_wake.py`（当前正好 **400** 行）。

**明确不授权**：`src/codist/channel_adapter.py`。P1-3 用**传参**解决，不要在执行器里塞督导语义：

- `supervisor_wake` 调用执行器时，`timeout` 传 `timeout_s + grace_s`（或 `None`），把「双条件回收」留在 `supervisor_wake` 自己手里；
- 这样 c3 的三种状态（只到 `timeout_s` / 只过宽限 / 都满足且无人响应）分别由你控制，执行器不需要知道宽限是什么。
- 如果你判断「不改 `channel_adapter.py` 就无法满足 c3」，**再 blocked**，写清「哪一行必须改、为什么不能从调用侧绕开」，我再放行。

## 三项 P1 的处置

| Finding | 处置 |
|---|---|
| P1-1 软水位不读延长值 | `_poll` 与 `_advance` 的软水位改为：**有预算状态时读 `SupervisorBudget.effective_budget_s`**，没有状态时回落 `config.budget_for(worker_type)`（不再硬编码 `"code"`）；介入唤醒包必须附实时 `status.json` 与 `stream.log` 尾部 |
| P1-3 物理超时绕过双条件 | 见上：改传参，回收判据留在 `supervisor_wake` |
| P1-4 值班熔断未门控常驻派发 | `_launch` 前查 `can_dispatch`，终态后 `record_dispatch` / `on_inflight_settled`；`on_breaker=pause` → 在途收尾后优雅暂停并写简报，`continue` → 写报留痕后重置计数 |

## 行数纪律（硬约束）

`supervisor_wake.py` 必须 **≤400 行**，也就是**净增 0**：可压缩的注释与文档串可以压掉；能放 `supervisor_budget.py` 的逻辑就放过去（它还有 3 行余量，也可以把 `supervisor_budget.py` 里更啰嗦的段落压一压再塞）。

**做不到就再 blocked**，写清「需要多少行、哪一段可以移到哪个文件」——不许自己突破 400，也不许去 `arch/**` 登记例外（那不是 worker 的写权）。

## 仍然禁止

`arch/**`、`drawings/**`、`prd/**`、`ledger/**`、`reviews/**`、`docs/PROGRESS.md`、`docs/plan.milestones.json`、`src/codist/{arch_ratchet,closure_model,portability,ledger_core,ledger_shapes}.py`；不写 Git、不写仓库账本、不建 DSH 子会话、不写 `run/inbox/*.done.json`。

## 收口要求

1. 补**真实闭环**测试（临时根 + 假通道）：`intervene extend` 之后常驻循环**不再**在旧水位暂停；`kill` 后进程树确实回收且 `status=="killed"`；c3 三态逐条断言。
2. 复跑自评审 `codex-r2.md`，P0/P1/P2 清零；`report.md` 里必须分别给出「常驻端消费 soft_budget 的真实闭环」与「值班熔断门控」的证据（文件 + 行号 + 输出 sha256）。
3. `drawings/DRW-0025.md` 里 T06 的 `not_consumed`（说「M9a 图内无下游任务消费」）与实际不符——**这条我在 rev2 补记，不算你的问题**，但你的 `report.md` 要写一句「本次把常驻消费接线落进了 `supervisor_wake`」以便我登记。
