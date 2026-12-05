# DRW-0025/T06 只读代码复审（R2）

你是独立只读评审者（`-s read-only`），严禁修改文件、严禁跑测试套件或全量命令，只读源码、图纸、PRD、裁定、测试与证据文件。

## 评审范围与对照权威

1. 施工合同：`drawings/DRW-0025.md` 的 **T06**（6 步、W-07、EP-07、`done_when`、`must_not`、`declarations`）与 `prd/PRD-0001.md` 的 `REQ-176` / `AC-202`（c1/c2/c3/c4）。
2. 督导裁定 R1：`dispatch/DRW-0025/T06/ruling-1.md`（新增授权 `src/codist/supervisor_wake.py` ≤400 行；明确不授权 `src/codist/channel_adapter.py`；要求以传参 `timeout_s + grace_s` 将 c3 双条件回收留在 `supervisor_wake`；要求 `supervisor_wake` 消费 `SupervisorBudget` 延长水位与值班熔断，补真实闭环测试）。
3. R1 评审清单：`dispatch/DRW-0025/T06/codex-r1.md`（原 `P0=0, P1=7, P2=3, P3=0`，共 10 项待验证清零）。
4. 本次改动文件（仅限白名单 4 个文件；`src/codist/channel_adapter.py` 未改动）：
   - `src/codist/supervisor_budget.py`（391 行，domain 层，≤400 行）
   - `src/codist/supervisor_wake.py`（392 行，service 层，≤400 行）
   - `src/codist/supervisor.py`（392 行，cli 层，≤400 行）
   - `tests/test_supervisor_budget.py`（含原有单元/契约测试 + 新增 `DaemonClosedLoop` 与 `Breaker.test_daemon_duty_breaker_pause_and_continue` 真实闭环测试）
5. 证据文件：`dispatch/DRW-0025/T06/run/01-C-01-red.out`、`16-C-02-r3.out`..`24-arch-check-r3.out` 与 `dispatch/DRW-0025/T06/run/gates.log`。

## 重点核查项（逐条对照 R1 的 10 项 Findings + 裁定 R1）

1. **R1 全部 10 项是否真正清零**：
   - **P1-1（真实软水位接线）**：`WakeService._launch` / `_poll` / `_advance` 是否按 `worker_type` 登记并消费 `SupervisorBudget.effective_budget_s`（无状态时回落 `config.budget_for(worker_type)`，不再硬编码 `"code"`），达限时是否附实时 `status.json` 与 `stream.log` 尾部；`intervene extend` 后常驻循环是否不再在旧水位暂停并能推进至 `accept`？
   - **P1-2（独立 CLI kill 不假报成功）**：`intervene --action kill` 先写 `pending_action="kill"`；无本地绑定时轮询等待常驻端取消进程树、记账并 `confirm_killed` 为 `status=="killed"` 才返回 `ok: true`；超时未确认报 `E_SUPERVISOR_BUDGET_ACTION`；是否有独立子进程 CLI 的真实闭环测试？
   - **P1-3（物理超时不绕过 c3 双条件，且不动 `channel_adapter.py`）**：`start_dispatch` 账本仍记 `timeout_s`，传给执行器的 `exec_run.group["timeout_s"]` 为 `timeout_s + grace_s`，双条件回收留在 `WakeService._poll` + `SupervisorBudget.evaluate`；真实 `custom-cli` 子进程闭环测试是否逐条验证 c3 三态（含真实墙钟超过 `timeout_s` 但宽限未满时进程仍存活）？
   - **P1-4（值班熔断门控常驻派发）**：`WakeService._launch` 与 `_tick` 激活前查 `can_dispatch()`，派发后 `record_dispatch`，终态后 `on_inflight_settled`；`on_breaker=pause` 是否不杀在途、收尾后写 `breaker_brief.md` 优雅暂停；`on_breaker=continue` 是否写报重置为 0 自动续跑且下一派发不重复熔断？
   - **P1-5（两阶段唤醒 `wake_pending`）**：先写 `wake_pending`（`wake_requested_at=None`），原子发布 `wake_packet.json` 后再转 `awaiting_intervention` 起算宽限；失败可重试不误算失联。
   - **P1-6（共享唤醒包锁与身份）**：`WakeService.publish` 与 `SupervisorBudget` 是否统一持 `budget.lock` 读写 `wake_packet.json`，严格解析拒重复键，按 `(schema, trigger, dispatch_id, wake_id)` 精确清理且不误覆盖无关包？
   - **P1-7（目录句柄钉死防 TOCTOU）**：Windows `CreateFileW` / `SetFileInformationByHandle` 与 POSIX `O_DIRECTORY|O_NOFOLLOW` + `dir_fd` 是否完整覆盖锁、读、原子替换与删包？
   - **P2-1 / P2-2 / P2-3**：大整数溢出 `timedelta` 上限校验、仅 `awaiting_intervention` 接受干预 + `wake_id` + `idempotency_key` 幂等重放、`complete_run` 不覆盖终态且自然完成清本轮包（假死切组保留已有 `soft_budget` 包兼容 T05）。
2. **架构、行数与合规纪律**：
   - `supervisor_budget.py`（391）、`supervisor_wake.py`（392）、`supervisor.py`（392）均 ≤400 行、类成员 ≤24、方法 ≤150；`channel_adapter.py` 未改；`supervisor_budget.py` 零导入 `service`/`io`/`cli`/`subprocess`、零墙钟调用；零新增错误码；`gates.log` 与 `.out` SHA-256 一致且 `01-C-01-red.out` 历史红证据有效。

## 输出格式

请按以下格式输出（简洁、给精确 `file:line`）：
- 结论：`PASS` / `FAIL`
- 计数：`P0=N, P1=N, P2=N, P3=N`
- 逐条 Findings（如有）：严重度、位置（`file:line`）、问题、修复建议。
