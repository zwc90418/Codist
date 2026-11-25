# DRW-0025 / T02 评审留痕与范围外风险清单（`known-risks.md`）

> 依据督导裁定 R2（`dispatch/DRW-0025/T02/ruling-2.md`）：r1–r4 全部 29 条 findings（`R1-1..R1-8`、`R2-1..R2-8`、`R3-1..R3-7`、`R4-1..R4-6`）逐条留痕。
> - 已修项共 **24 条**（r1 8 条于 r2 修、r2 8 条于 r3 修、r3 7 条于 r4 修、r4 的测试 mock 缺陷 `R4-4` 按裁定 R2 §1 于本轮修）。
> - 未采纳（裁定为 T02 范围外、转入后续加固）共 **5 条**（`R4-1`、`R4-2`、`R4-3`、`R4-5`、`R4-6`），全部归属 `M9b/M10 加固待办`（`owner=supervisor`，`due=2026-12-31`）。

## 一、未采纳（范围外）Findings（5 条）

| id | 判据 | 现状 | 归属 |
|---|---|---|---|
| `R4-1` | T02 `steps[2].expect`、`expected[X-01]` 与 PRD `AC-198/c1` 仅要求同一项目并发启第二个督导被 `run/supervisor/supervisor.lock` 排他锁拒绝、首实例在途状态不受损且退出可重入；不包含「读取配置期间外部将项目根路径换走再在取锁前换回的 TOCTOU 防护」，且改动 `agents_config.resolve` 及其 legacy 配置路径超出 T02 授权写集。 | `supervisor.py` 通过 `pin_project_root` 无跟随打开并持有项目根句柄/fd、在 `_pin_dir` 取锁与 `logs` 读取时复核 `expected_root_id`，但配置加载仍调用既有的 `agents_config.resolve(root)` 按路径读取。 | `M9b/M10 加固待办`（owner=supervisor，due=2026-12-31） |
| `R4-2` | T02 `steps[2].expect`、`done_when.fail[0]`、`expected[X-01]` 与 PRD `AC-198/c1` 仅要求使用 `run/supervisor/supervisor.lock` 操作系统级排他锁防双开、退出自动释放无陈旧 PID 死锁；不包含「运行中外部将 `run/` 目录整棵移走重建时对 POSIX 项目根 fd 额外加锁以防在途 `on_tick` 重叠」。 | Windows 全程持有不共享删除的 `root`/`run`/`supervisor` 目录句柄阻止移走重建；POSIX 锁持在 `run/supervisor/supervisor.lock`，仅在每轮 tick 前与停机前通过 `verify_live()` 核验 `root->run->supervisor->supervisor.lock` 三级 inode，未对项目根 fd 加 `flock`。 | `M9b/M10 加固待办`（owner=supervisor，due=2026-12-31） |
| `R4-3` | T02 `steps[3].expect`、`expected[X-02]` 与 PRD `AC-198/c5` 仅要求 `ops.jsonl` 超限自动轮转保留 `.1` 且 `logs --tail/--since/--level` 过滤准确；不包含「调低 `max_bytes` 触发缩限迁移且恰好横跨读者先后打开 `ops.jsonl` 与 `.1` 两次 `open` 之间的跨代快照协调」。 | `_open_log_pair` 仅在普通轮转导致 `cur_id == bak_id` 时重试，缩限迁移通过先轮转再裁剪 `.1` 后发布新 `ops.jsonl` 消除两步发布间隙重复，但打开 `.1` 后未再复核 `ops.jsonl` 当前 inode。 | `M9b/M10 加固待办`（owner=supervisor，due=2026-12-31） |
| `R4-5` | T02 `steps[3].expect`、`expected[X-02]` 与 PRD `AC-198/c5` 仅要求 `ops.jsonl` 超限轮转与 `logs` 过滤准确；不包含「调低 `max_bytes` 后仅旧 `.1` 超限且裁剪维护失败时的当前记录回滚/幂等事务语义」。 | `OpsLog.append` 先将当前记录写入 `ops.jsonl` 并 `fsync`，随后再调用 `_trim_backup_if_oversized` 检查并原子裁剪超限 `.1`；若后者 I/O 失败会向上抛错，已写入的当前行不回滚。 | `M9b/M10 加固待办`（owner=supervisor，due=2026-12-31） |
| `R4-6` | T02 `steps[2].expect`、`expected[X-01]` 与 PRD `AC-198/c1` 仅要求优雅停机（当前 tick 收尾退 0）与可注入停止条件；不包含「在 `stop_check()` 回调执行函数体内部并发收到 OS 信号时保证 `signal` 优先于 `stop_check` 归因」。 | `request_stop()` 仅在 `_stop_cause is None` 时锁存 `"signal"`，但 `_stop_reason()` 在 `stop_check()` 返回 `True` 后直接赋值 `"stop_check"`，未再次判空。 | `M9b/M10 加固待办`（owner=supervisor，due=2026-12-31） |

## 二、已修复 Findings（24 条，含 r1–r3 全部与 r4 唯一指定修复项 `R4-4`）

| id | 判据 | 现状 | 归属 |
|---|---|---|---|
| `R1-1` | T02 `steps[2].do`（`SIGINT`/`SIGTERM` 优雅停机）与 `expected[X-01]`：信号处理器调用 `Event.set()` 存在 CPython 3.12 非重入锁自锁风险。 | `request_stop()` 只写实例属性 `_stop_cause`，默认等待改用单调时钟与 50 ms 短睡眠轮询，不再使用 `threading.Event`。 | `已修（r2）` |
| `R1-2` | T02 `steps[3].do`/`expect` 与 `AC-198/c5`：Windows 并发 `logs` 读句柄与 `ops.jsonl` 轮转冲突抛 `PermissionError` 会终止持锁督导。 | Windows 读/写句柄均共享删除权限，轮转使用 `SetFileInformationByHandle` 句柄重命名，读侧在 `_open_log_pair` 中处理轮转窗口并保留双读句柄并发追加测试。 | `已修（r2）` |
| `R1-3` | T02 `expected[X-01]`/`X-02`（不破坏在途与项目内文件）：路径检查与打开分离、未拒 Windows junction 与日志祖先链接。 | `_pin_dir` 与 `_open_file_fd` 通过 Windows `FILE_FLAG_OPEN_REPARSE_POINT` / POSIX `O_NOFOLLOW + dir_fd` 逐级钉住目录并校验句柄属性（延伸加固项拆至 `R2-1`/`R2-2` 及后续轮次）。 | `已修（r2）` |
| `R1-4` | T02 `steps[2].expect`、`done_when.fail[0]` 与 `AC-198/c1`：强杀重入测试须确认被杀进程已持锁。 | `_wait_ready()` 核对锁与心跳中的当前 `proc.pid`、心跳 `tick >= 1` 以及该 PID 启动记录后的 `supervisor.tick` 条目后再强杀或拍快照。 | `已修（r2）` |
| `R1-5` | T02 `steps[3].expect`、`expected[X-02]` 与 `AC-198/c5`：单条日志超过 `max_bytes` 导致日志超限。 | `OpsLog.append` 在触盘前将超长条目截断为 `truncated: true`；若元信息本身仍超限则拒绝并报 `E_FIELD_OUT_OF_RANGE`，保持原文件字节不变。 | `已修（r2）` |
| `R1-6` | T02 `steps[4].expect`、`expected[X-03]`：超长纯数字串在 `int(raw)` 抛未捕获 `ValueError` 破坏退 2 / `E_FIELD_OUT_OF_RANGE` 契约。 | `supervisor._parse_positive_int` 捕获 `int(raw)` 的 `ValueError` 并转为 `E_FIELD_OUT_OF_RANGE` 退 2，负例覆盖 5000 位数字且断言 `ops.jsonl` 不变。 | `已修（r2）` |
| `R1-7` | T02 `expected[X-01]` 与架构纪律 R6 错误分类：锁系统调用的全部 `OSError` 均误报为 `E_SUPERVISOR_ALREADY_RUNNING`。 | `_is_lock_contention` 仅映射平台明确的锁竞争错误，其余 `OSError`（如 `ENOLCK`）报 `E_INTERNAL`，并有单测验证。 | `已修（r2）` |
| `R1-8` | ARCH 成员预算（每类 ≤24 成员）：`SupervisorLoop` 字段加方法共 25 超过上限 24。 | 移除冗余 `_stop_event` 后 `SupervisorLoop` 为 6 个直接方法 + 14 个实例字段 = 20 成员（≤24）。 | `已修（r2）` |
| `R2-1` | T02 `steps[2]/[4]` 项目根输入校验：`run` 和 `logs` 先 `resolve()` 显式 `--root`，导致根本身为链接时接受目标目录。 | `pin_project_root` 在 `resolve()` 前无跟随打开原始根入口，拒绝 symlink/reparse point 且目标目录不被触碰；双 CLI 负例覆盖（配置读取期 TOCTOU 另列 `R4-1`）。 | `已修（r3）` |
| `R2-2` | T02 `expected[X-01]` 单实例与在途状态：POSIX 持锁后心跳与日志重新按路径定位目录，移走目录后可能写进新目录。 | 心跳与日志写入直接复用 `SupervisorLock.verify_live()` 返回的已钉住目录句柄/fd，不按路径重定位（在途 `on_tick` 内 `run` 重建另列 `R4-2`）。 | `已修（r3）` |
| `R2-3` | T02 `expected[X-01]`/`X-02` 不破坏其他文件：硬链接锁/日志文件可通过常规文件校验并被截断或追加。 | Windows（`nNumberOfLinks > 1`）与 POSIX（`st_nlink > 1`）均在可写句柄打开后、截断/追加前拒绝硬链接，单测验证宿主文件字节不变。 | `已修（r3）` |
| `R2-4` | T02 `steps[2]/[3]` 读/写边界：POSIX 未使用 `O_NONBLOCK`，FIFO 可能在 `fstat` 前阻塞。 | POSIX `_open_file_fd` 使用 `O_NONBLOCK` 并在同一 fd 上验 `S_ISREG`，将 `ELOOP`/`EISDIR`/`ENXIO` 映射为 `E_FIELD_OUT_OF_RANGE`。 | `已修（r3）` |
| `R2-5` | T02 `steps[3].expect` 与 `must_not[3]`：Windows 读句柄与心跳替换共享冲突会导致督导退出。 | `read_heartbeat` 使用共享删除句柄，`_rotate_file` 对瞬时共享冲突有界重试 3 次，仍冲突时延后发布记 `supervisor.heartbeat_deferred` 并保持循环存活。 | `已修（r3）` |
| `R2-6` | T02 `steps[3].expect` 与 `AC-198/c5`：`logs` 查询跨普通轮转可能把同一代日志读两遍。 | `_open_log_pair` 比较当前与备份文件的 `(st_dev, st_ino)`，命中同一代时最多重试 3 次，单测验证跨普通轮转零重复（缩限迁移交错窗口另列 `R4-3`）。 | `已修（r3）` |
| `R2-7` | T02 `steps[3].expect`、`expected[X-02]` 与 `AC-198/c5`：既有 `ops.jsonl` 大于新 `max_bytes` 时轮转会留下超限 `.1`。 | `OpsLog.append` 遇到 `size > self.max_bytes` 时按新上限裁剪尾部写入 `.1` 并发布新 `ops.jsonl`，确保两份文件均 `<= max_bytes`。 | `已修（r3）` |
| `R2-8` | T02 `steps[2].do`（可注入停止条件）：等待期消费一次性 `stop_check()` 真值后未锁存，可能多跑一轮 tick。 | `_stop_reason()` 首次命中 `stop_check` 即锁存 `_stop_cause = "stop_check"`，一次性回调单测断言仅执行 1 轮。 | `已修（r3）` |
| `R3-1` | T02 `steps[2]/[4]` 项目根校验：仅 `lstat` 检查后仍按名称重新 `resolve()`，校验与使用分离。 | 替换为上下文管理器 `pin_project_root`，全程持有根句柄/fd 并将 `root_id` 作为 `expected_root_id` 传入 `_pin_dir` 复核（配置读取期 TOCTOU 另列 `R4-1`）。 | `已修（r4）` |
| `R3-2` | T02 `expected[X-01]` POSIX 锁身份核验：`verify_live()` 漏验项目根到 `run` 的身份关系。 | `_Pinned` 保留四元组 `(sup_dir, sup_dfd, run_dfd, root_dfd)`，`verify_live()` 核验 `root->run`、`run->supervisor`、`supervisor->supervisor.lock` 三级身份，独立 `root->run` 漂移单测通过（在途 `on_tick` 另列 `R4-2`）。 | `已修（r4）` |
| `R3-3` | T02 `steps[3].expect` 与 R6 错误分类：心跳写入任意 `PermissionError` 均被降级为 `heartbeat_deferred`。 | 仅替换阶段 `_HeartbeatSharingConflict` / Windows `winerror in (32, 33)` 触发延后，其余 `OSError`（如临时文件创建 `PermissionError`）映射为 `E_INTERNAL` 抛出。 | `已修（r4）` |
| `R3-4` | T02 `steps[3].expect` 与 `AC-198/c5`：缩限迁移先写 `.1` 再换 `ops.jsonl`，两步发布间隙查询返回重复记录。 | `OpsLog.append` 缩限时改为先将 `ops.jsonl` 轮转为 `.1`，再原子替换为裁剪内容，最后原子发布新 `ops.jsonl`；发布间隙查询单测断言零重复（横跨两次打开窗口另列 `R4-3`）。 | `已修（r4）` |
| `R3-5` | T02 `steps[3].expect`、`expected[X-02]` 与 `AC-198/c5`：仅旧 `.1` 超限时普通追加后 `.1` 仍超限。 | 新增 `_trim_backup_if_oversized` 对超限 `.1` 做有界尾部裁剪并原子替换，单测验证仅 `.1` 超限时追加后两份文件均 `<= 512` 字节（失败回滚另列 `R4-5`）。 | `已修（r4）` |
| `R3-6` | T02 `steps[3].expect` 与 R21 资源上限：`_tail_bytes_fitting` 反向拼完整行，超长末行读取无上界。 | `_tail_bytes_fitting` 改为单次最多读取 `max_bytes + 1` 字节并按 `\n` 边界截齐；50 KiB 无换行单行测试计数断言读取 `<= 513` 字节并返回 `b""`。 | `已修（r4）` |
| `R3-7` | T02 `steps[2].do` 停机归因：`request_stop()` 无条件覆写已锁存的 `"stop_check"`。 | `request_stop()` 改为仅在 `self._stop_cause is None` 时锁存 `"signal"`，先 `stop_check` 后 `SIGTERM` 单测断言 `stopped_by == "stop_check"`（反向顺序另列 `R4-6`）。 | `已修（r4）` |
| `R4-4` | 督导裁定 R2 §1 指定本轮唯一修复项（关联 T02 `steps[3].expect` / `AC-198/c5` 心跳失败语义验证）：`tests/test_supervisor_loop.py` 全局 mock `os.open` 在 POSIX 上会先拦截取锁时的根目录打开报 `E_FIELD_OUT_OF_RANGE`，未能到达心跳临时文件创建分支。 | `tests/test_supervisor_loop.py` 中 `deny_hb_tmp` 已收窄为仅拦截满足 `(flags & (os.O_CREAT \| os.O_EXCL)) == (os.O_CREAT \| os.O_EXCL)` 且文件名匹配 `.heartbeat.json.*.tmp` 的调用，其余 `os.open` 委托原实现，并断言命中次数 `== 1`、错误码 `== "E_INTERNAL"`、路径 `== "/run/supervisor/heartbeat.json"`。 | `已修（r4 后按裁定 R2 §1）` |
