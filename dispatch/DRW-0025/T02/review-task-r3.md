# 独立代码复审题目：DRW-0025 / T02（r3 — 复核 r2 全部 5 条 P1 + 3 条 P2 修复）

你是本仓独立只读代码评审者。**严禁修改任何文件，严禁运行测试套件**；请逐条复核 `dispatch/DRW-0025/T02/codex-r2.md` 中的 **5 条 P1 与 3 条 P2** 是否已全部彻底修复，并检查是否引入新问题。

## r2 8 条发现逐项修复清单

1. **[P1-1] 显式项目根链接在 `resolve()` 前被解析（原 `supervisor.py:122`）**：
   - 新增 `supervisor_loop.verify_root_entry(project, root)`，在 `supervisor.py` 的 `_run` 与 `_logs` 中**先于** `agents_config.project_root(...)` 调用，对原始未解析路径执行 `os.lstat` 并拒绝 symlink / `FILE_ATTRIBUTE_REPARSE_POINT` / 非目录。
   - `tests/test_supervisor_loop.py`（`LoopAndLogs`）新增对 `--root <root_link>`（指向 `real_target` 的 Windows junction / POSIX symlink）的 `logs` 与 `run` 双负例，断言均退 2 报 `E_FIELD_OUT_OF_RANGE` 且 `real_target/run` 未被创建。
2. **[P1-2] POSIX 单实例锁与运行期写入目录身份解绑（原 `supervisor_loop.py:216`）**：
   - `SupervisorLock` 持锁期间通过 `self._stack` 全程保持 `_pin_dir` 钉住的目录句柄/描述符（Windows 持不共享删除的 `run` 与 `supervisor` 目录句柄，内核禁止运行期移走/重建；POSIX 持 `root`/`run`/`supervisor` `dir_fd`）。
   - 新增 `SupervisorLock.verify_live()`：每次运行期写入（启动日志、tick、心跳、停机日志）均复用 `self.lock.verify_live()` 返回的同一已验证 `_Pinned` 身份，并在 POSIX 上核对 `run_dfd -> "supervisor"` 与 `sup_dfd -> "supervisor.lock"` 的 `(st_dev, st_ino)` 未漂移；`SupervisorLoop` 所有运行期心跳和日志写入均传入 `pinned`。
3. **[P1-3] 硬链接文件误截断风险（原 `supervisor_loop.py:227`）**：
   - Windows `_win_open` 校验 `BY_HANDLE_FILE_INFORMATION` 偏移 40 的 `nNumberOfLinks`；POSIX `_open_file_fd` 校验 `os.fstat(fd).st_nlink`；所有可写句柄（`lock`、`append` 及覆写目标检查）一律拒绝 `nlink > 1`；POSIX 新建目录/文件权限收紧为 `0o700` / `0o600`。
   - `tests/test_supervisor_loop.py`（`LoopAndLogs`）新增硬链接 `supervisor.lock` 与硬链接 `ops.jsonl` 双负例，断言拒绝报 `E_FIELD_OUT_OF_RANGE` 且原目标文件 `victim.txt` 字节 `b"precious-data"` 完整不变。
4. **[P1-4] POSIX FIFO 阻塞打开（原 `supervisor_loop.py:140`）**：
   - POSIX `_open_file_fd` 使用 `O_NOFOLLOW | O_NONBLOCK` 打开，捕获 `ELOOP`/`EISDIR`/`ENXIO` 映射为 `E_FIELD_OUT_OF_RANGE`，并在同一 `fd` 上 `os.fstat` 校验 `S_ISREG` 与单链接。
5. **[P1-5] Windows 心跳替换共享冲突终止督导（原 `supervisor_loop.py:184`）**：
   - 新增 `read_heartbeat(root)` 走共享删除读句柄（`tests/test_supervisor_loop.py` 的 `_wait_ready` 已改用它）；
   - `_write_atomic_pinned` 走 `_rotate_file`（Windows 使用 `SetFileInformationByHandle` `FILE_RENAME_INFO_EX` POSIX 语义并对共享冲突做最多 3 次 5ms 有界重试；POSIX 使用 `os.replace(..., src_dir_fd, dst_dir_fd)`）；
   - `SupervisorLoop._maybe_write_heartbeat` 对重试后仍持续的共享冲突做降级延后（保留既有完整 `heartbeat.json`、记 `warn` `supervisor.heartbeat_deferred`、不推进 `_last_heartbeat_at`，督导持续运行不退出）；
   - `Telemetry` 新增心跳替换 `PermissionError` 注入测试，验证督导存活跑完 2 ticks、下一 tick 成功发布且 `read_heartbeat` 非空。
6. **[P2-1] `logs` 跨轮转重复读取同一代（原 `supervisor_loop.py:313`）**：
   - 新增 `_open_log_pair(pinned)` 预先打开 `(ops.jsonl, ops.jsonl.1)` 句柄对并比较 `(st_dev, st_ino)`，命中同一代时最多重试 3 次，最终仍同代则去重关闭重复句柄；
   - `Telemetry` 新增在打开 `ops.jsonl` 后立即触发轮转的注入测试，验证 `read_ops_logs` 返回条目零重复。
7. **[P2-2] 已有超限 `ops.jsonl` 在新较小上限下留下超限 `.1`（原 `supervisor_loop.py:271`）**：
   - `OpsLog.append` 在 `size > self.max_bytes` 时经 `_tail_bytes_fitting` 裁剪尾部完整行原子写入 `ops.jsonl.1`，再原子写入新行到 `ops.jsonl`，确保两份文件均严格 `<= self.max_bytes`；
   - `Telemetry` 新增「旧文件 > 512 字节 + 新合法条目以 `max_bytes=512` 追加」验证，断言迁移后 `ops.jsonl` 与 `ops.jsonl.1` 均 `<= 512` 字节。
8. **[P2-3] 等待期间一次性 `stop_check()` 结果丢失（原 `supervisor_loop.py:375`）**：
   - 将 `_signal_received` 合并为 `_stop_cause: str | None`，`_stop_reason(max_ticks)` 首次命中 `"stop_check"` / `"max_ticks"` 即锁存至 `_stop_cause`（同时保持 `SupervisorLoop` 成员数为 20 ≤ 24）；
   - `SingleInstance.test_graceful_signal_oneshot_stop_and_lock_system_error` 新增仅在等待期返回一次 `True` 的一次性 `stop_check` 回调，断言仅执行 1 个 tick 且 `stopped_by == "stop_check"`。

## 规模与最新收据核对

- 文件行数与天花板：`src/codist/supervisor_loop.py` = **383 行**（≤400，最长函数 21 行，`SupervisorLoop` 6 方法 + 14 字段 = 20 成员 ≤24，`SupervisorLock` 12 成员 ≤24）；`src/codist/supervisor.py` = **178 行**（≤400，最长函数 31 行，`SupervisorCli` 6 成员）；`tests/test_supervisor_loop.py` = **456 行**（最长函数 84 行）。
- 授权写集仍严格限定 7 个文件；能力基线 470 条、冻结摘要不变。
- `dispatch/DRW-0025/T02/run/gates.log` 最新收据：`01`（C-01 真红 exit=1）、`02f`（C-02 exit=0）、`03f`（C-03 exit=0）、`04f`（C-04 exit=0）、`05j`（T02 四模块 31/31 exit=0）、`05k`（五模块 37 例 1 失败，仍为既有 `REVIEW-PATH` 引起的 `test_agents_config.py:172`）、`06c`（`arch check` exit=0）。

> 关于 `05k`（`test_agents_config.py:172`）：与 r2 同口径，该失败属外部 `REVIEW-PATH` 改动导致、需督导裁定五模块门禁，请客观写入 `summary`，不计入 T02 自身代码缺陷。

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
