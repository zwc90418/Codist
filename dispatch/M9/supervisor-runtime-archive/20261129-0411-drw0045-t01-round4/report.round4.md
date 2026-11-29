# DRW-0045/T01 施工报告（最后一轮 — 达自审轮次上限收口）

- **Dispatch ID**: `D-978f6b59194f46f8be60688ad5481fc1`
- **Run ID**: `70d524854a7e44f7a1349200aa0acfdb`
- **终态声明**: `max_rounds_reached`（已写入 `run/workers/70d524854a7e44f7a1349200aa0acfdb/terminal.json`）
- **自审最后一轮结论**: `fail`（第 3 轮：`reviews/D-978f6b59194f46f8be60688ad5481fc1-r3.json`，SHA-256 `1f155bed1324a3121e8cfc480d1fa4e13fd18462205e26e2a0971f3b52d9ee16`）

## 一、本班 3 条目标项状态（全部已修、红绿成对并通过基线评审零复发）

| 原编号 | 主题 | 状态 | 实现要点与测试覆盖 |
|---|---|---|---|
| 原 F-08（P1，R20） | 冷恢复一律 fail-closed | **已修并零复发** | 删除 `cold_restored`/`disk_incomplete` 冷恢复信任路径；`bridge_report_allowed` 严格要求当前活跃宿主会话的内存确认（`state is not None and rd in state["confirmed"]`），内存清空或冷重建后收口一律拒收；重投冷恢复完成轮次时零重启、保留主回执并在 `.rejected.json` 写出匹配且可区分的 `reason="cold_recovery_resubmit"` 回执（`test_r5_f08_f02_f03_final_hardening` `finding="F-08"`）。 |
| 原 F-02（P2） | 冷重建非法重投目标路径 | **已修并零复发** | `_process_request` 无论 `_validate_request` 是否失败均通过 `_disk_round_handled(file_rd)`（带 `os.path.lexists` 保护，保持单次句柄打开）核对该轮已有磁盘终态；冷重建未收录第 33 轮（>128 文件后）收到缺字段重投时写 `review-result-33.rejected.json`，原 `review-result-33.json` 完整保留（`finding="F-02"`）。 |
| 原 F-03（P2） | 配额耗尽后的改写与 >32 轮通知 | **已修并零复发** | 删除 `_limit_notified_rounds` 的 32 轮硬顶与跳过改写分支；配额耗尽后每个合法轮次 `1..max_rounds` 改写时原地原子覆写自身单份拒绝回执以匹配新 `request_sha256`（文件数严格有界 `<= max_rounds`，非法/越界名写 0 份），第 33 轮及改写均拿到匹配回执（`finding="F-03"`）。 |

## 二、门禁与证据（全部红证均早于对应实现修改）

| 步 | 证据 | 退出 | SHA-256 |
|---|---|---:|---|
| C-01（首轮红证，5 项实测失败） | `run/workers/70d524854a7e44f7a1349200aa0acfdb/c01.log` | 1（预期） | `7749904c071043b59df4682348b138850160276c8e02071ebf8a6d4ba2b9f418` |
| 第 2 轮增量红证（9 项失败） | `run/workers/70d524854a7e44f7a1349200aa0acfdb/c01-r2.log` | 1（预期） | `e9b7a3fd1932c589bcffd5a5661cbe919cb040535b93402427a1d4f6e7eb2ec4` |
| 第 3 轮增量红证（3 项失败） | `run/workers/70d524854a7e44f7a1349200aa0acfdb/c01-r3.log` | 1（预期） | `adab7cbebb8a9c54ddb30f6f585b8eced82ecebd44434f682d496c77861386c0` |
| C-02（19/19 通过） | `run/workers/70d524854a7e44f7a1349200aa0acfdb/c02.log` | 0 | `a2cc7668e30da14b7e85185b0c4a360e358cef6c7738f63b4f25435c05bed91d` |
| C-03（185 项通过、1 跳过） | `run/workers/70d524854a7e44f7a1349200aa0acfdb/c03.log` | 0 | `53dcd1486a5802a5ddf93fa6963b19bd40cf652a530f4b0e8f554bec5ca64315` |
| C-04（`findings: []`） | `run/workers/70d524854a7e44f7a1349200aa0acfdb/c04.log` | 0 | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |
| 回归（`test_review_channel` + `test_worker_entry`，68/68 通过） | `run/workers/70d524854a7e44f7a1349200aa0acfdb/regression.log` | 0 | `4db0fbcb593ac92feac00df803a95acb5defa48b112ada6d82e79da93798239f` |

- 规模与写集：`src/codist/review_channel.py` **1413/1415** 行（较本班起点 1414 行净减 1 行）、`src/codist/worker.py` **399/400** 行（净增 0）、`src/codist/worker_prompt.py` **399/400** 行（原地微调、净增 0）；仅修改声明写集内文件，未改动回归跑道及禁止路径。

## 三、宿主桥 3 轮自审记录与剩余待裁决项

- **第 1 轮（baseline）**（`reviews/D-978f6b59194f46f8be60688ad5481fc1.json`）：`fail`；本班 3 条目标项均无复发，基线检出 7 项（F-01、F-02 P1；F-03..F-07 P2）。
- **第 2 轮（delta）**（`reviews/D-978f6b59194f46f8be60688ad5481fc1-r2.json`）：`fail`；核销 **F-01**（未确认/超时前报拒作 delta 基线）、**F-03**（不可读回执仅在调用方无摘要时匹配）、**F-05**（受限字段优先入 64 键审计预算）、**F-06**（`_seen_files` 淘汰后未变已完成请求零计费空轮询）、**F-07**（Windows `_pid_alive` 显式 ctypes 签名与查询错误区分 + 取消前先验活）；余 F-02、F-04 及新增 F-08、F-09。
- **第 3 轮（delta）**（`reviews/D-978f6b59194f46f8be60688ad5481fc1-r3.json`）：`fail`；核销 **F-08**（直接前报摘要跨进程传入 `review_report.prior_receipt`）、**F-04**（`live` 引用计数保护活跃实例锁不被 256 上限淘汰）、**F-09**（仅对 Python 解释器检查 `-m` 且按组在执行边界校验、不因未用备用组阻断主组）。达 3 轮上限，余 **4 项（2 P1 + 2 P2）** 停下等人工裁决：
  1. **F-10（P1，回归）**：`_host_review_cmd` 与 `_run_review` 的 `prior_receipt` 包装器写了 `ps or expected_sha`，会覆盖 `review_report.verify_run_evidence` 回读更早祖先时传入的显式 `expected_sha`，导致第 3 轮 delta 链把第 1 轮报告拿去与第 2 轮摘要比对。**下一步（1 行可修）**：改为 `expected_sha or ps`（或仅在 `path == prior_rel` 且 `expected_sha is None` 时补入 `ps`），并补 3 轮完整 delta 链通过用例。
  2. **F-02（P1，R20）**：`_unsafe_cli_argv` 已覆盖绝对/相对/模板展开路径与 Python `-m`，但跳过所有以 `-` 开头的参数（如 `--script=<workspace>`）与 `-c` 内联代码；`custom-cli` 本身接受任意通用 CLI 参数，仅靠桥层静态启发式无法穷尽未知 CLI 哪些选项加载脚本。**建议裁决**：明确 `HostReview` 是否只允许白名单原生通道（或要求 `custom-cli` 在 `agents.json` / `channel_adapter` 层声明可信代码边界），还是在 `_unsafe_cli_argv` 同步检查 `--flag=<path>` 等值段即可放行。
  3. **F-11（P2，R18）**：进程内注入 `runner` 路径临时替换 `ChannelAdapter.execute` / `review_report.prior_receipt` 在多派发并发交叠时存在还原竞态（仅影响测试/进程内 `runner`，隔离真实子进程无此问题）。**下一步**：在模块加载时安装一次基于 `threading.local()` 的永久轻量分发器或通过上下文参数传递，不再在请求期修改类/模块属性。
  4. **F-12（P2，R21）**：同时存活 >256 个不同 key 后全部关闭时，`_dec_live` 仅递减 `live` 未立即回收已可淘汰的历史条目。**下一步（2 行可修）**：在 `_dec_live` 递减后若 `len(cls._RUN_STATES) > 256`，在 `_RUN_STATES_LOCK` 内同步淘汰 `live == 0` 条目并补 257 实例高峰后空闲用例。
