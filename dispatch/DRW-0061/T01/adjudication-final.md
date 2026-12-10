# DRW-0061/T01 累计 baseline @2 硬止损裁定

## 结论

正式累计报告 `reviews/D-57a18ec4615c4bdc94e4748421290ce6.json`（SHA-256 `8225f53a523a90f59174ce2a789d1b94f1a6d41fc2e3d1d813ba6f64957e2ce8`）结论 **fail**：P0=0 / P1=1 / P2=1 / P3=0。这触发了 DRW-0061 设计 §6 的硬止损。

**当前不受理 DRW-0061/T01，不登记 ARCH rev74，不重建 T02，不派 T03，不继续同模块补丁。** 需操作员在下列 A/B 中选定新的架构或验收时序口径。

##  Findings 核定

### F-01 P1：裸任务激活丢失其成立时的图纸激活绑定

- 正式反例：seq 1 注册 A；seq 2 在 t+3 激活 A；seq 3 在 t 以裸 `T01` 激活任务；seq 4 在 t 再次激活 A；seq 5–7 在 t 请求、启动并以 `propose_pending` 结束。
- 完整回放可以解析驻留 attempt；但因果集合遗漏 seq 2，`commit_time` 停在 t。按该时点过滤后，seq 3 发生时没有活动图纸，任务激活被忽略，随后 seq 4 不能补回任务归属，`terminal_attempt=None`。
- 督导使用真实恢复夹具、仅把任务 object 改为裸 `T01` 并插入上述激活时序，动态复现成功：`full_attempt_found=true`、`projected_attempt_found=false`、首次激活不在因果集合。
- 证据：`dispatch/DRW-0061/T01/supervisor-evidence/final-p1-probe.out`。
- 根因：`_causal_scope_seqs` 的 `acts[d]` 只保留最近一次图纸激活；`task_history` 只保留任务事件 seq，没有保留“裸任务被解析时所用的那次激活 seq”。因此后激活覆盖了任务成立时的绑定。

### F-02 P2：关闭事件测试夹具使用了非法 actor

- `tests/test_supervisor_recovery_boundaries.py:159–162` 从 `drawing.activated` 复制 actor 构造 `drawing.closed`，继承 `supervisor`。
- `ledger_core.allowed_roles('drawing.closed')` 实测唯一允许角色为 `validator`。两轮激活用例中的关闭记录不能由正式账本产生。
- 该问题不推翻 C-27 的投影断言，但必须在下一次合法修复中改为 validator actor，不能继续用不可产生的账本事实作回归。

## 真实账本影响面

- head 1863 的只读 census：裸 `task.activated` **0 条**；裸任务激活后、派工前同图再次激活的序列 **0 条**。
- 因此本次 P1 是真实契约边界缺陷，但当前生产账本没有触发样本。证据：`dispatch/DRW-0061/T01/supervisor-evidence/bare-task-census.json`。

## 方案

### A. 新图承接“任务激活绑定”根治（推荐）

- 新开 DRW-0062 repair 图，DRW-0061/T01 superseded 跳过；ARCH rev73 暂不升版。
- 在纯域投影中显式保存任务激活成立时的绑定 `(task_seq, drawing_id, revision, activation_seq)`。裸任务按当时的活动图纸解析并绑定该次激活；后续同图激活不得覆盖此绑定。因果投影纳入确切绑定激活，而不是 `acts[d]` 的最近值。
- 同时修复 F-02 夹具 actor；新增未来首次激活、裸任务、后激活、请求/启动/结束的完整回归，并保留全限定任务正例与无活动图 fail-closed 反例。
- 新图累计 @2 P0/P1=0 并受理后，ARCH rev74 再将 `supervisor_recovery_projection` 由 planned 转 existing。
- 代价：一张新 repair 图、一轮有界施工、一次累计 @2；不缩需求、不改变公开输入语义。

### B. 调整验收时序：延期裸短标识兼容，显式 fail-closed

- 新开 DRW-0062，明确当前只支持全限定任务标识；裸短标识在写入/投影入口显式拒绝，不再静默误恢复。
- 本次先验收全限定路径，裸短标识兼容延后到 M10C。真实账本 census 为 0，无历史迁移样本。
- 代价：表面代码更少，但这是**收窄既有输入语义**，属于 REQ-178 禁区③，需要操作员明确授权；并违反“不缩范围”的默认纪律。若未来出现历史裸标识，只能 fail-closed，不能自动恢复。
- 督导不推荐：它把真实边界缺陷转成兼容性缺口，且仍需新图与 @2，不能省掉修复。

## 执行边界

- 当前累计包 `dc13d7b953bfc3280586c530f2a43caf24d38c81d188f1f01904076ec622410d` 与 diff `a3e6d3faba3bef96824430375c20a5acb7f9ec5e57405d4ccdf79aa0a8d48c8b` 保留为失败证据，不再作为放行依据。
- 旧终态唤醒包核验后归档；不手改账本或评审报告。
- 操作员选择前，唯一动作是等待 A/B 决策；T02/T03/DRW-0059 收口继续阻塞。
