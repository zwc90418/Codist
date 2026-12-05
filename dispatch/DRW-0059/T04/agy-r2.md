root agent idle; waiting up to 2h0m0s for 1 background task(s)
正在后台运行 `tests.test_supervisor_bundle -v` 回归验证，等待任务完成通知。
`test_supervisor_bundle_state`（6/6 全绿）、`git diff --check`（0）、行数（399/399/400）与 `arch check`（仅既知 `review_checks.py` 与 planned 告警）已通过；等待后台全量 `tests.test_supervisor_bundle -v` 完成通知。
**结论：`DRW-0059 rev2 / T04` R2 修复完成，`astra-r2` 写集内 7 条 P1（F02/F04/F05/F08/F10/F12/F11）与 3 条 P2（F13/F14/POSIX 探针）全部在硬顶与写集边界内关闭，未改禁写文件、未 commit，完整回执已写入 [report-r2.md](file:///F:/codist/dispatch/DRW-0059/T04/report-r2.md)。**

### 关键修复摘要

| ID | 状态 | 核心落点 |
| --- | --- | --- |
| **F02** | 已修 | [supervisor_bundle_state.py](file:///F:/codist/src/codist/supervisor_bundle_state.py#L171-L185)、[check_active_dispatch_ledger](file:///F:/codist/src/codist/supervisor_bundle_state.py#L359-L370) 默认 `require_present=True`，校验 `requested` + `started` + 排除 `ended`/`reconciled` + 当前 `IN_FLIGHT` attempt 与 pin；[handle_request](file:///F:/codist/src/codist/supervisor_bundle.py#L296-L297) 与 [_wrapped_run](file:///F:/codist/src/codist/supervisor_bundle.py#L372-L373) 建包前后双重核验；C-14/C-15/C-16/C-17 夹具补齐真实启动事件。 |
| **F04** | 已修 | [check_round_consistency](file:///F:/codist/src/codist/supervisor_bundle_state.py#L332-L358) 在判重、重建、首次领取之前统一校验首绑 + `rd` + `rdc` + 回执 + 报告 + 账本 `review.requested` + 磁盘清单，孤立 `rdc` 与“首绑+真实报告仍在、`rd`/`rdc`/回执被删”均直接报 `E_REVIEW_RECORD_STALE`、零新增调用。 |
| **F05** | 已修 | [sign_admit_token / verify_admit_token](file:///F:/codist/src/codist/supervisor_bundle_state.py#L217-L222) 以 `host.key` 签发并逐字段认证 `(repo_id, task, dispatch_id, run_id, round, request_sha256, at)` HMAC 凭证；从 `BundleProducer.__init__`、`BundleProducer.recover`、`wrap_execute` 彻底移除 `facts_provider`（生产仅走 `_collect_default_facts`）。 |
| **F08** | 已修 | [backup_publish_targets / restore_publish_targets](file:///F:/codist/src/codist/supervisor_bundle_state.py#L94-L114) 写前按与发布相同规则验证两份旧目标；异常时分两条独立 `try/except` 分别恢复并回读字节，任一失败不跳过另一文件且显式报告 `rollback_failed(...)`。 |
| **F10** | 已修 | [_produce_with_key](file:///F:/codist/src/codist/supervisor_bundle.py#L271) 发布前强制校验 `bind_round_request`（`rb-*`）；C-16 覆盖 `produce` 与 `handle_request` 同轮不同摘要竞争回归。 |
| **F12** | 已修 | [_verify_handle_review_result](file:///F:/codist/src/codist/supervisor_bundle.py#L246-L253) 与 [_finalize_bridge_completion](file:///F:/codist/src/codist/supervisor_bundle.py#L334-L340) 仅在返回成功、预期报告路径、摘要、材料绑定和最终磁盘回执全部通过后签出 `rdc-*` `completed`，且不吞 `BundleError`。 |
| **F11** | 已修 | 不改 `review_channel.py`，在 `_install_host_review_hook` 挂接 [_wrapped_poll / _cold_recover_host](file:///F:/codist/src/codist/supervisor_bundle.py#L329-L347)，于冷重启首次 `poll_once()` 前按持久记录重建 `task.diff` 与 `code-bundle.json`；C-16 子进程改用 `host.poll_once()` 验证逐字节恢复与零新增调用。 |
| **F13/F14/POSIX/F16** | P2 已修 3、记 note 1 | `wrap_execute` 区分未提交注册且 `load_persisted_baseline` 要求 `mreg-*`（F13）；`_run_gate_isolated` 进程退出后再核算一次输出目录（F14）；POSIX 分支输出 `POSIX_ISOLATION_UNPROVEN`（不假绿）；F16（`tests/test_supervisor_bundle.py` 未登记 rev2 writes）已记 note。 |

### 验证与行数

- `python -X utf8 -m unittest tests.test_supervisor_bundle_state -v`：退出码 **`0`**（`Ran 6 tests in 5.462s OK`）
- `python -X utf8 -m unittest tests.test_supervisor_bundle -v`：退出码 **`0`**（`Ran 3 tests in 50.775s OK`）
- `git diff --check`：退出码 **`0`**
- 行数硬顶：[supervisor_bundle_state.py](file:///F:/codist/src/codist/supervisor_bundle_state.py) **399**（≤400）、[supervisor_bundle.py](file:///F:/codist/src/codist/supervisor_bundle.py) **399**（≤400）、[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) **400**（净增 **0**）
- `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`：退出码 **`2`**（仅既知 `review_checks.py 1817→1893` 红与 planned 告警；T04 文件 0 报错）
