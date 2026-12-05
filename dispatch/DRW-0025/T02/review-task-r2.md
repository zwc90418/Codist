# 独立代码复审题目：DRW-0025 / T02（r2 — 复核 r1 全部 3 条 P1 + 5 条 P2 修复）

你是本仓独立只读代码评审者。**严禁修改任何文件，严禁运行测试套件**；请逐条复核 `dispatch/DRW-0025/T02/codex-r1.md` 中的 **3 条 P1 与 5 条 P2** 是否已全部彻底修复，并检查是否引入新问题。

## r1 8 条发现逐项修复清单

1. **[P1-1] 信号处理器重入 `Event` 锁死锁（原 `supervisor_loop.py:305`）**：
   - 已彻底移除 `threading.Event`；信号处理器 `lambda sig, _f: self.request_stop(sig)` 只写普通属性 `self._signal_received = signum`，零锁、零系统调用。
   - `_wait_next_tick` 改为 `time.monotonic()` 截止 + `time.sleep(min(rem, 0.05))` 循环检查 `_stop_reason(max_ticks)`。
2. **[P1-2] Windows 并发 `logs` 读取与 `ops.jsonl` 轮转冲突（原 `supervisor_loop.py:212`）**：
   - Windows 读句柄（`_WIN_MODES["read"]`）与写句柄（`_WIN_MODES["append"]`）均使用 `FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE (0x07)`；
   - `_rotate_file` 在 Windows 上使用 `SetFileInformationByHandle(FileRenameInfoEx=22, Flags=0x03 [REPLACE_IF_EXISTS|POSIX_SEMANTICS])`，POSIX 使用 `os.replace(..., src_dir_fd=dir_fd, dst_dir_fd=dir_fd)`；
   - `read_ops_logs` 在 `_pin_dir` 内直接打开文件并捕获 `FileNotFoundError` 处理轮转窗口；
   - `tests/test_supervisor_loop.py`（`Telemetry`）新增并发测试：同时持有 `ops.jsonl` 与 `ops.jsonl.1` 打开的读句柄期间连续追加并多次触发轮转，验证零异常且两个文件均 ≤512 字节。
3. **[P1-3] 路径/打开分离 TOCTOU 及 symlink/Windows junction 防御（原 `supervisor_loop.py:140`）**：
   - 新增 `_pin_dir(root, create=...)`：Windows 对 `root`、`run`、`supervisor` 逐级以不共享删除（`0x03`）+ `FILE_FLAG_BACKUP_SEMANTICS | FILE_FLAG_OPEN_REPARSE_POINT` 打开目录句柄，并经 `GetFileInformationByHandle` 对已打开句柄校验非 `FILE_ATTRIBUTE_REPARSE_POINT` 且确为目录；POSIX 以 `O_RDONLY | O_DIRECTORY | O_NOFOLLOW` + `dir_fd` 逐级打开。
   - 所有文件打开（`supervisor.lock`、`ops.jsonl`、`ops.jsonl.1`、`heartbeat.json` 目标校验）均经 `_open_file_fd`（Windows `FILE_FLAG_OPEN_REPARSE_POINT` + `GetFileInformationByHandle` 校验常规非重解析文件，POSIX `O_NOFOLLOW` + `dir_fd` + `os.fstat` `S_ISREG`），且 `OpsLog.append` 对已验证 `fd` 调用 `os.fstat(fd)` 判大小后再决定是否轮转；`read_ops_logs` 同样经 `_pin_dir(create=False)` 拒绝祖先链接。
   - `tests/test_supervisor_loop.py`（`LoopAndLogs`）新增 Windows `mklink /J` junction（POSIX symlink）负例，验证 `logs` 与 `run` 均退 2 报 `E_FIELD_OUT_OF_RANGE`。
4. **[P2-1] `proc4` 强杀前就绪与首轮快照竞态（原 `tests/test_supervisor_loop.py:158`）**：
   - `_wait_ready(proc)` 现严格绑定 `proc.pid`：核对 `supervisor.lock` `pid == proc.pid`、`heartbeat.json` `pid == proc.pid` 且 `tick >= 1`，且 `ops.jsonl` 中在 `supervisor.started(pid=proc.pid)` 之后已落盘 `supervisor.tick`，再做快照或 `proc4.kill()`。
5. **[P2-2] 单条记录大于 `max_bytes` 越界（原 `supervisor_loop.py:211`）**：
   - `OpsLog.append` 在碰盘/轮转前检查 `len(line) > self.max_bytes`：先压缩为 `{"at", "event", "level", "truncated": True}`；若仍超限，在改动任何文件前抛 `E_FIELD_OUT_OF_RANGE`。
   - `Telemetry` 新增超大载荷压缩断言 + 极小 `max_bytes=16` 拒收且现有文件字节不变断言，并验证 `ops.jsonl` 与 `ops.jsonl.1` 均 `<= 512`。
6. **[P2-3] 超长纯数字串触发 `int(raw)` 未捕获 `ValueError`（原 `supervisor.py:56`）**：
   - `_parse_positive_int` 捕获 `int(raw)` 的 `ValueError` 并映射为 `E_FIELD_OUT_OF_RANGE`（退 2）；
   - `LoopAndLogs` 新增 `"9" * 5000` 对 `logs --tail` 与 `run --max-ticks` 两条负例，验证退 2、stderr 含 `E_FIELD_OUT_OF_RANGE` 且 `ops.jsonl` 字节与 mtime 不变。
7. **[P2-4] 锁系统调用全量 `OSError` 误报已有实例（原 `supervisor_loop.py:147`）**：
   - 新增 `_is_lock_contention(exc)`，仅将平台明确的锁竞争错误映射为 `E_SUPERVISOR_ALREADY_RUNNING`，其余 `OSError` 映射为既有码 `E_INTERNAL`（不新增错误码）；
   - `SingleInstance.test_graceful_signal_and_lock_system_error` 新增 mock `OSError(errno.ENOLCK, ...)` 断言 `code == "E_INTERNAL"`。
8. **[P2-5] `SupervisorLoop` 成员数超 24（原 `supervisor_loop.py:278`）**：
   - 移除 `_stop_event` 与信号安装方法（迁至模块级 `_signal_guard`）；当前 `SupervisorLoop` 为 **6 个直接方法 + 14 个实例字段 = 20 成员（≤ 24）**。

## 规模与最新收据核对

- 文件行数：`src/codist/supervisor_loop.py` = **395 行**（≤400，最长函数 26 行）；`src/codist/supervisor.py` = **176 行**（≤400，最长函数 31 行）；`tests/test_supervisor_loop.py` = **384 行**。
- 授权写集仍严格限定 7 个文件；未触碰任何禁区；能力基线仍 470 条、冻结摘要不变。
- `dispatch/DRW-0025/T02/run/gates.log` 最新收据：`01`（C-01 真红 exit=1）、`02d`（C-02 exit=0）、`03d`（C-03 exit=0）、`04d`（C-04 exit=0）、`05f`（T02 四模块 31/31 exit=0）、`05g`（五模块 37 例 1 失败，仍为既有 `REVIEW-PATH` 引起的 `test_agents_config.py:172`）、`06b`（`arch check` exit=0）。

> 关于 `05g`（`test_agents_config.py:172`）：请明确区分「T02 代码/测试/收据本身是否已清零 P0/P1/P2」与「R1 五模块 `05-targeted` 外部阻塞是否需由督导裁定」，不要把外部 `REVIEW-PATH` 的未提交改动混成 T02 代码缺陷；若 T02 自身代码/测试/收据零 P0/P1/P2，请把外部阻塞状态客观写入 `summary`。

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
