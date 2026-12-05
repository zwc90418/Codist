# 独立代码复审题目：DRW-0025 / T02（r4 — 复核 r3 全部 2 条 P1 + 4 条 P2 + 1 条 P3 修复）

你是本仓独立只读代码评审者。**严禁修改任何文件，严禁运行测试套件**；请逐条复核 `dispatch/DRW-0025/T02/codex-r3.md` 中的 **2 条 P1、4 条 P2 与 1 条 P3** 是否已全部彻底修复，并检查是否引入新问题。

## r3 7 条发现逐项修复清单

1. **[P1-1] 显式项目根校验与后续操作解耦（原 `supervisor.py:122`）**：
   - 将 `verify_root_entry` 替换为上下文管理器 `supervisor_loop.pin_project_root(project, root)`：无跟随打开项目根句柄/fd（Windows 用不共享删除 `0x03` + `FILE_FLAG_OPEN_REPARSE_POINT`，POSIX 用 `O_RDONLY | O_DIRECTORY | O_NOFOLLOW`），在 `supervisor.py` 的 `_run` 与 `_logs` 全程持有该句柄，并把句柄身份 `root_id = (vol/dev, ino)` 通过 `expected_root_id=root_id` 传入 `SupervisorLoop` 与 `read_ops_logs`，在 `_pin_dir` 打开根目录时严格复核身份一致。
   - `tests/test_supervisor_loop.py`（`LoopAndLogs`）新增校验后根身份漂移（`expected_root_id=(0, 0)`）对 `read_ops_logs` 与 `SupervisorLoop.run` 双负例，断言均拒收报 `E_FIELD_OUT_OF_RANGE`。
2. **[P1-2] POSIX `verify_live()` 漏验 `root -> run`（原 `supervisor_loop.py:195`）**：
   - `_Pinned` 现保存 4 元组 `(sup_dir, sup_dfd, run_dfd, root_dfd)`；`SupervisorLock.verify_live()` 在 POSIX 上同时核对全部 3 级身份链：`(run_dfd, "run", root_dfd)`、`(sup_dfd, "supervisor", run_dfd)`、`(lock_fd, "supervisor.lock", sup_dfd)`；任一漂移立即报 `E_INTERNAL` 终止循环（Windows 侧全程持不共享删除的 `root`/`run`/`supervisor` 句柄，内核禁止移走或重建）。
   - `SingleInstance.test_graceful_signal_oneshot_stop_and_lock_system_error` 新增模拟 `root -> run` inode 漂移用例，断言 `verify_live()` 立即抛 `E_INTERNAL`。
3. **[P2-1] 心跳写入任意 `PermissionError` 均被降级（原 `supervisor_loop.py:358`）**：
   - 新增内部异常 `_HeartbeatSharingConflict`；`_is_replace_sharing_error` 仅匹配 `_HeartbeatSharingConflict` 或 Windows 替换阶段共享冲突 `winerror in (32, 33)`；`_write_atomic_pinned` 仅在 `defer_sharing=True` 且替换阶段 `_rotate_file` 遇共享冲突时转为 `_HeartbeatSharingConflict`。
   - `SupervisorLoop._maybe_write_heartbeat` 仅对 `_HeartbeatSharingConflict` 延后记 `supervisor.heartbeat_deferred`，其余 `OSError`（含创建临时文件的 `PermissionError`）映射为 `E_INTERNAL` 抛出。
   - `Telemetry` 分开验证替换阶段 `_HeartbeatSharingConflict`（延后不崩溃、下轮成功）与临时文件创建 `PermissionError`（抛 `E_INTERNAL`）。
4. **[P2-2] 缩限迁移两次发布间查询重复记录（原 `supervisor_loop.py:261`）**：
   - `OpsLog.append` 在 `size > self.max_bytes` 时改为：先有界裁剪尾部 `trimmed`，再**先 `_rotate_file(ops.jsonl -> ops.jsonl.1)`**，随后原子替换 `ops.jsonl.1` 为 `trimmed`，最后原子发布新 `ops.jsonl`；全程任意时刻（含最后一步失败前）同一批记录不会同时出现在 `ops.jsonl` 与 `ops.jsonl.1`，彻底消除重复窗口。
   - `Telemetry` 新增在 `ops.jsonl.1` 发布后、`ops.jsonl` 发布前插入 `read_ops_logs` 查询，断言返回条目零重复。
5. **[P2-3] 仅备份 `.1` 超限时未约束（原 `supervisor_loop.py:259`）**：
   - 新增 `OpsLog._trim_backup_if_oversized(pin)`，普通追加后若既有 `ops.jsonl.1` 大于 `self.max_bytes` 亦按有界尾部裁剪并原子替换，确保两份文件均 `<= self.max_bytes`。
   - `Telemetry` 新增「当前 `ops.jsonl` 很小、仅 `.1` > 512 字节」用例，追加后断言两份文件均 `<= 512` 字节。
6. **[P2-4] 缩限迁移读取成本无上界（原 `supervisor_loop.py:236`）**：
   - `_tail_bytes_fitting` 改为单次 `seek(size - min(size, max_bytes + 1))` + `read(min(size, max_bytes + 1))`，严格按 `max_bytes + 1` 读取并按 `\n` 边界截齐；无法完整容纳的末行直接返回 `b""`。
   - `Telemetry` 新增 50 KiB 无换行单行文件测试，计数验证总读取字节 `<= 513` 且返回 `b""`。
7. **[P3-1] 信号可覆写已锁存的首次停止原因（原 `supervisor_loop.py:347`）**：
   - `request_stop()` 改为仅在 `self._stop_cause is None` 时才写入 `"signal"`；
   - `SingleInstance` 新增 `stop_check` 先锁存、随后 `request_stop(SIGTERM)` 到达的顺序测试，断言 `summary2.stopped_by == "stop_check"`。

## 规模与最新收据核对

- 文件行数与天花板：`src/codist/supervisor_loop.py` = **396 行**（≤400，最长函数 24 行，`SupervisorLoop` 6 方法 + 14 字段 = 20 成员 ≤24，`SupervisorLock` 13 成员 ≤24，`OpsLog` 7 成员 ≤24）；`src/codist/supervisor.py` = **178 行**（≤400，最长函数 31 行，`SupervisorCli` 6 成员）；`tests/test_supervisor_loop.py` = **544 行**（最长函数 133 行）。
- 授权写集仍严格限定 7 个文件；能力基线 470 条、冻结摘要不变。
- `dispatch/DRW-0025/T02/run/gates.log` 最新收据：`01`（C-01 真红 exit=1）、`02g`（C-02 exit=0）、`03g`（C-03 exit=0）、`04g`（C-04 exit=0）、`05l`（T02 四模块 31/31 exit=0）、`05m`（五模块 37 例 1 失败，仍为既有 `REVIEW-PATH` 引起的 `test_agents_config.py:172`）、`06d`（`arch check` exit=0，确认 `supervisor_loop -> agents_config` 合法）。

> 关于 `05m`（`test_agents_config.py:172`）：与 r2/r3 同口径，该失败属外部 `REVIEW-PATH` 改动导致、需督导裁定五模块门禁，请客观写入 `summary`，不计入 T02 自身代码缺陷。

## 输出格式要求

1. 明确给出 `verdict`（`pass` 或 `fail`）以及 `P0 / P1 / P2 / P3` 计数。
2. 如有剩余或新发现问题，逐条写明 `[P0|P1|P2|P3]`、`file:line`、问题事实与修复建议。
3. 文末附一个单独的 `json` 代码块，形状严格对齐 `dispatch/DRW-0025/T01/codex-r8.json`：
   ```json
   {
     "verdict": "pass",
     "findings": [],
     "summary": "..."
   }
   ```
