# DRW-0059 rev2 / T04 修复 R2 回执（关闭 astra-r2 写集内 7 条 P1 + 3 条 P2）

## 结论

- 独立评审 `dispatch/DRW-0059/T04/astra-r2.md` 指出的 **全部 7 条写集内 P1（F02、F04、F05、F08、F10、F12、F11）均已在 T04 写集与硬顶内全部关闭**，无需新增拆分文件或触碰 `review*.py` 等禁写文件。
- 顺手关闭 **3 条 P2（F13、F14、POSIX 探针）**；**F16**（`tests/test_supervisor_bundle.py` 未登记在 rev2 `declarations.writes`）按本轮边界保留现状并登记为 P2 note，待后续图纸修订补登。
- 全部自证通过：`tests.test_supervisor_bundle_state` 6/6 全绿（exit 0）、`tests.test_supervisor_bundle` 3/3 全绿（exit 0）、`git diff --check`（exit 0）、三份源码行数均不超硬顶（`399 / 399 / 400`，`supervisor_wake.py` 净增 `0`）、`arch check` 仅余既知 `review_checks.py 1817→1893` 红（DRW-0056/T02 WIP）与 planned 告警。
- 未 commit，未改图纸/账本/PRD/ARCH/禁写文件，全部改动保留在工作树。

---

## 逐条修复清单

### 写集内 P1（7/7 已关闭）

| ID | 状态 | 修复位置 | 实现摘要与回归覆盖 |
| --- | --- | --- | --- |
| **F02** | 已修 | `src/codist/supervisor_bundle_state.py:171-185, 359-370`；`src/codist/supervisor_bundle.py:296-297, 372-373`；`tests/test_supervisor_bundle_state.py:251-355, 391, 476, 757, 838, 862, 956` | `check_active_dispatch_ledger` 默认改为 `require_present=True`（并在 `handle_request` 与 `_wrapped_run` 显式传 `require_present=True`）；通过共用 `_scan_dispatch_events` 校验 `dispatch.requested` 与 `dispatch.started` 完整身份，排除 `ended`/`reconciled`，并复核 `resident_attempts` 的 `IN_FLIGHT` 状态与当前活动图 `pin`；在建包后、`claim_round_invocation` 前**再次复核**。C-12 覆盖缺账本、缺派工（含生产桥 `_wrapped_run` 路径）、未启动、已结束、已 reconciled、被新派工顶替、建包期间结束全部零调用；C-14/C-15/C-16/C-17 正例夹具均补齐真实 `dispatch.requested` + `dispatch.started`。 |
| **F04** | 已修 | `src/codist/supervisor_bundle_state.py:332-358`；`src/codist/supervisor_bundle.py:271, 289, 323, 368`；`tests/test_supervisor_bundle_state.py:478-503` | 以 `HostBundleState.check_round_consistency` 取代仅在缺首绑分支运行的检查，并在 `_produce_with_key`、`handle_request`、`_wrapped_run`、`_cold_replay_proc` 的判重/重建/首次领取**之前**统一调用：孤立 `rdc` 无 `rd` 直接 `E_REVIEW_RECORD_STALE`（不再提前被 `handle_request` 报 `E_FIELD_OUT_OF_RANGE`）；`adm` 与真实报告/回执/账本 `review.requested` 仍在但 `rd`/`rdc`/回执被删一律 `E_REVIEW_RECORD_STALE`。C-14 通过公开 `handle_request` 与 `produce` 覆盖两类反例，均断言 `E_REVIEW_RECORD_STALE`、零新增调用。 |
| **F05** | 已修 | `src/codist/supervisor_bundle_state.py:217-222`；`src/codist/supervisor_bundle.py:15-16, 204, 255-270, 353, 370, 382-390`；`tests/test_supervisor_bundle_state.py:409-435` | 移除共享全局 `_ADMIT_TOKEN` 与 `_DEFAULT_FACTS_PROVIDER`；改由 `sign_admit_token`/`verify_admit_token` 用 `host.key` 对 `(schema, repo_id, task, dispatch_id, run_id, round, request_sha256, at)` 签发并逐字段校验 HMAC-SHA256 凭证，复制后改 `request_sha256`、`at` 或伪造 token 一律拒绝 `E_FIELD_OUT_OF_RANGE`（且 `host.key` 缺失且存在回滚证据时按 `E_REVIEW_RECORD_STALE` fail-closed、不重建状态目录）。从 `BundleProducer.__init__`、`BundleProducer.recover`、`wrap_execute` 彻底收走 `facts_provider` 参数（生产只走 `_collect_default_facts`）；C-14 断言三个生产入口传入 `facts_provider` 均抛 `TypeError`，以及修改已签发 `AdmittedRequest` 字段被拒。 |
| **F08** | 已修 | `src/codist/supervisor_bundle_state.py:94-114`；`src/codist/supervisor_bundle.py:236-244`；`tests/test_supervisor_bundle_state.py:880-933` | 抽出 `backup_publish_targets` / `restore_publish_targets`：首次写入前按与发布相同的规则（非链接、普通文件、`st_nlink == 1`）验证并备份 `task.diff` 与 `code-bundle.json`；异常回滚时在**独立 `try/except`** 中分别恢复 `code-bundle.json` 与 `task.diff` 并逐字节回读确认，任一恢复失败不阻断另一文件恢复，并在异常信息中显式报告 `rollback_failed(<filename>: ...)`。C-17 补齐“新旧 diff 确实不同”的普通回滚、发布前旧 manifest 多硬链接拒绝（两文件均不动）、以及“写完新 diff 后旧 manifest 变多硬链接”回归（`task.diff` 仍逐字节恢复、异常显式报告 `code-bundle.json` 恢复失败）。 |
| **F10** | 已修 | `src/codist/supervisor_bundle.py:271`；`tests/test_supervisor_bundle_state.py:768-804` | 将 `st.bind_round_request(...)` 放入所有入口共用的 `_produce_with_key` 发布前路径（同时覆盖 `prior` 与首次路径）。C-16 增加 `handle_request` 与 `produce` 同轮不同摘要竞争回归（胜者绑定 `rb-*` 后、写 `rd-*` 前触发败者 `produce`），断言败者 `E_REVIEW_RECORD_STALE`、胜者清单字节不变、调用总数为 `1`。 |
| **F12** | 已修 | `src/codist/supervisor_bundle.py:246-253, 302-304, 334-340, 348-351, 376-378`；`tests/test_supervisor_bundle_state.py:806-864` | `handle_request` 经 `_verify_handle_review_result` 仅在返回 `(0, json_str, ...)`、JSON 含预期报告路径 `reviews/<did>.json`（或 `-r<N>`）、可选 `sha256`/`report_sha256` 匹配、磁盘报告存在且 `_verify_consumer_report` 校验通过（不再被 `suppress(ValueError)` 吞掉 `BundleError`）时才写 `rdc-*` `completed`；生产桥将 `complete_round_invocation` 延后到 `_wrapped_proc` 中的 `_finalize_bridge_completion`，仅在 `orig_proc` 返回 `ok=True / status=completed / exit_code=0`、无 `_pending_receipts`、磁盘回执与报告绑定全部复验通过后才写 `rdc-*`。C-16 覆盖 `None`、exit 0 空输出、无报告 JSON、报告校验 `BundleError` 与生产桥外层配置漂移 5 例，均只留 `rd-*` claim、无 `rdc-*`。 |
| **F11** | 已修 | `src/codist/supervisor_bundle.py:314-333, 343-347, 381`；`tests/test_supervisor_bundle_state.py:667-695` | 在不修改 `review_channel.py` 的前提下，于 `_install_host_review_hook()` 同步挂接 `HostReview.poll_once`（`_wrapped_poll`）：冷启动 `HostReview` 首次轮询前按持久 `rd`/`rdc`/`adm` 与 `_seen_files` 执行一次 `_cold_recover_host`，经 `_cold_replay_proc` 恢复已消费轮次的 `task.diff` 与 `code-bundle.json` 并确认报告绑定，后续轮询不再重复触发。C-16 的新 Python 子进程保留 `review-request-1.json` 与 `review-result-1.json`、删除两份清单文件，调用正常生产轮询 `host.poll_once()`（及第二次 `host.poll_once()`），验证两份文件逐字节恢复、sha256 一致、评审调用数 `0`。 |

### P2 处理情况

| ID | 状态 | 说明与证据 |
| --- | --- | --- |
| **F13** | 已修 | `classify_managed_dispatch(..., allow_uncommitted=False)` 在 `wrap_execute` 启动入口传 `allow_uncommitted=True`（区分“同身份未提交 `md` 无 `mreg`”与已提交/冲突）；`load_persisted_baseline` 强制要求存在且身份匹配的 `mreg-*`（`supervisor_bundle_state.py:292-331`，`supervisor_bundle.py:387`）。C-14 通过 `wrap_execute` 实测中断后一致重试提交 `mreg-*`、已提交重复拒绝、冲突 `run_id` 拒绝及缺 `mreg-*` 时 `BundleProducer.recover` 返回 `None`。 |
| **F14** | 已修 | `_run_gate_isolated` 在门禁进程退出后、接受退出码前再执行一次 `over_fn()` 核算输出目录字节上限（`supervisor_bundle.py:211-213`）。C-17 补“超额输出后立即退出（无 sleep）”用例，断言返回 `(2, "gate output exceeded byte budget")`。 |
| **POSIX 探针** | 已修 | C-14 子进程隔离探针仅在真正执行了 Windows 文件隔离断言分支时打印 `ISOLATED_OK`，POSIX 分支明确打印 `POSIX_ISOLATION_UNPROVEN` 并断言不输出 `ISOLATED_OK`（`tests/test_supervisor_bundle_state.py:454-467`）。 |
| **F16** | Note | `tests/test_supervisor_bundle.py` 未登记在 `DRW-0059 rev2` `declarations.writes`（本轮按要求适配该文件以匹配移除 `facts_provider`、HMAC 令牌、活跃派工账本校验与严格完成校验，保留三条原 AC-229 业务断言；未修改图纸，留待后续图纸修订补登）。 |

---

## 自证命令与结果

| 检查项 | 命令 | 退出码 | 结果摘要 |
| --- | --- | ---: | --- |
| T04 六条验收 + R2 回归 | `python -X utf8 -m unittest tests.test_supervisor_bundle_state -v` | `0` | `Ran 6 tests in 5.462s OK`（C-12…C-17 含 F02/F04/F05/F08/F10/F11/F12/F13/F14/POSIX 全部通过） |
| T01 三条原业务回归 | `python -X utf8 -m unittest tests.test_supervisor_bundle -v` | `0` | `Ran 3 tests in 50.775s OK`（三条原业务断言全部保留并通过） |
| 差异格式卫生 | `git diff --check` | `0` | 无输出 |
| 源码行数硬顶 | `supervisor_bundle_state.py` / `supervisor_bundle.py` / `supervisor_wake.py` | `0` | **399**（≤400）/ **399**（≤400）/ **400**（净增 **0**，3 insertions / 3 deletions） |
| 架构检查 | `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` | `2` | 仅余既知 `E_ARCH_RATCHET_GROWTH`（`src/codist/review_checks.py` 1817→1893，DRW-0056/T02 WIP）与 `W_ARCH_PLANNED_MATERIALIZED` / `W_ARCH_BUDGET_UNCALIBRATED` 告警；T04 三个源码文件 0 报错 |

---

## 纪律核对

- 写集严格限定在：`src/codist/supervisor_bundle_state.py`、`src/codist/supervisor_bundle.py`、`src/codist/supervisor_wake.py`、`tests/test_supervisor_bundle_state.py`、`tests/test_supervisor_bundle.py`（另写本报告 `dispatch/DRW-0059/T04/report-r2.md`）。
- 禁写文件（`review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`code_bundle.py` 等）零改动。
- 未新增账本事件类型、未改队列 schema、未改图纸/账本/PRD/ARCH、未执行 `git commit`。
