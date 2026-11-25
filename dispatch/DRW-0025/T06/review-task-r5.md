# DRW-0025/T06 只读代码复审（R5，按裁定 R2 收口）

你是独立只读评审者（`-s read-only`），严禁修改文件、严禁跑测试套件或全量命令，只读源码、图纸、PRD、裁定、测试与证据文件。

## 裁定 R2 严重度硬口径（必须严格遵守）

- **findings 只有引用 `AC-202`（c1–c4）或 `drawings/DRW-0025.md` T06 的 `expect` / `must_not` 才算 P0/P1；其余一律归为 advisory（P2/P3），不得标为 P0/P1。**
- 督导在 `dispatch/DRW-0025/T06/ruling-2.md` 已明确划定本单验收面仅为 **AC-202 c1–c4**，并将 `codex-r4.md` 中其余四项加固项明确**转债**（owner=supervisor，due=M9b，不在本单修）：
  1. R4 P1 #1：快速完成与重启的 `dispatch.started` 幂等补账；
  2. R4 P1 #3：重启带旧包时的孤儿核验；
  3. R4 P2 #1：POSIX `.del` 恢复；
  4. R4 P2 #2：`@1` 快照兼容。

## 评审范围与对照权威

1. 施工合同：`drawings/DRW-0025.md` 的 **T06**（6 步、W-07、EP-07、`done_when`、`must_not`、`declarations`）与 `prd/PRD-0001.md` 的 `REQ-176` / `AC-202`（c1/c2/c3/c4）。
2. 督导裁定：`dispatch/DRW-0025/T06/ruling-1.md` 与 `dispatch/DRW-0025/T06/ruling-2.md`。
3. 上轮复审：`dispatch/DRW-0025/T06/codex-r4.md`（原 `P0=0, P1=4, P2=2, P3=0`，其中 P1 #2 与 P1 #4 在本轮修复，其余 4 项已由 R2 转债）。
4. 本轮 R2 授权改动与行数（全部 ≤400 行，无 `arch/**` 例外）：
   - `src/codist/channel_adapter.py`（283 行，io 层）：新增受督导模式（调用方传 `TreeControl` 或 `control.runner` 且 `timeout_s=None` 时不设独立截止，透传 `timeout=None`）；无 `control` 默认路径保持正整数校验（`None` 拒收报 `E_FIELD_OUT_OF_RANGE`）；`agy` 通道 `timeout is None` 省略 `--print-timeout`。
   - `src/codist/process_tree.py`（246 行，io 层）：`_run_tree` 在无 `control` 时拒绝 `timeout=None`（`E_FIELD_OUT_OF_RANGE`）；有 `control` 且 `timeout=None` 时 Windows `_wait` 与 Linux `_LINUX_OWNER` 均跳过独立 deadline，仅等进程退出或 `control.cancel()` 显式回收进程树。
   - `src/codist/worker_receipt.py`（397 行，domain 层）：承接原 `supervisor_wake.py:47-93` 红步骤核验助手（`_out_actual_exit`/`_parse_red_records`/`_verify_red_evidence`，纯 `read` 回调注入，不引入 `service`/`io`/`cli` 依赖）。
   - `src/codist/supervisor_wake.py`（351 行，service 层）：保留同名别名 `from .worker_receipt import _out_actual_exit, _parse_red_records, _verify_red_evidence`；`start_dispatch` 删去假无限值改传 `exec_timeout = timeout if group["channel"] == "dsh" else None`；本地停滞回收 `_poll`（`active.stalled`）改传 `clear_wake=True` 在完成前按本轮身份清掉失效 `soft_budget` 包。
   - `src/codist/supervisor_budget.py`（396 行，domain 层）：未改动（保持 R4 状态）。
   - `src/codist/supervisor.py`（395 行，cli 层）：未改动（保持 R4 状态）。
   - `tests/test_supervisor_wake.py`：仅修改 R2 2a 授权的两处 `Stall` 断言（`assert_stall_switch` 与 `test_consecutive_stalls_persist_across_pause_and_restart`），其余全部断言逐字未动。
   - `tests/test_supervisor_budget.py`：更新 `start_dispatch` 传 `None` 断言，并新增 `DaemonClosedLoop.test_executor_supervised_no_deadline_and_negative_cases` 覆盖：①无 `control` 传 `None` 拒绝（`ChannelAdapter` 与 `process_tree.run_process` 均报 `E_FIELD_OUT_OF_RANGE`）；②`agy` 传 `control` + `timeout_s=None` 省略 `--print-timeout`；③有 `control` 传 `None` 执行器不按时长杀、仅在 `control.cancel()` 后回收真实进程树。
5. 最新证据文件：`dispatch/DRW-0025/T06/run/01-C-01-red.out`、`43-C-02-r6.out`..`51-arch-check-r6.out` 与 `dispatch/DRW-0025/T06/run/gates.log`（第 43–51 行，57 项定向测试全绿、`arch check` 退出 0）。

## 本轮核查重点

1. **R4 P1 #2（AC-202 c3 执行器无独立截止）**：核查 `channel_adapter.py`、`process_tree.py`、`supervisor_wake.py` 与回归测试是否严格满足 R2 §1 五条限定，默认路径无回归，`agy` 无 `Nones`，受督导 `None` 只在 `cancel()` 后回收。
2. **R4 P1 #4（本地停滞清包 + R2 2a）**：核查 `supervisor_wake.py` 本地停滞回收是否按本轮身份清理失效 `soft_budget` 包，且 `tests/test_supervisor_wake.py` 确实只改了两处 `Stall` 断言。
3. **行数与分层红线（T06 `must_not`）**：核查所有改动文件 ≤400 行，`worker_receipt.py` / `supervisor_budget.py` 均无 `domain -> service/io/cli` 违规依赖，未改任何禁写路径。
4. **证据完整性**：核查 `gates.log` 第 1 行红证据与第 43–51 行 `t06-r6` 证据文件名、哈希、退出码一致。

## 输出格式

请按以下格式输出（简洁、给精确 `file:line`）：
- 结论：`PASS` / `FAIL`（P0/P1 清零即 `PASS`；仅 advisory P2/P3 时仍为 `PASS`）
- 计数：`P0=N, P1=N, P2=N, P3=N`
- 逐条 Findings（如有）：严重度、引用的 AC-202 条款或 T06 `expect`/`must_not`（P0/P1 必填，否则标 advisory P2/P3）、位置（`file:line`）、问题、修复建议。
