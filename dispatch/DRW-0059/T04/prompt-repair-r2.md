# DRW-0059 rev2 / T04 修复 R2：关闭独立评审 astra-r2 的写集内 P1

## 你的身份与边界

你是 `DRW-0059/T04` 的修复 worker。**先完整读** `dispatch/DRW-0059/T04/astra-r2.md`（P0=0/P1=7/P2=4）、当前工作树、`drawings/DRW-0059.md` 的 T04 块和 `dispatch/M10/investigation-supervisor-bundle.md`。只改 T04 写集：`src/codist/supervisor_bundle_state.py`、`src/codist/supervisor_bundle.py`、`src/codist/supervisor_wake.py`、`tests/test_supervisor_bundle_state.py`、`tests/test_supervisor_bundle.py`。**禁改** `review*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`code_bundle.py`；**禁增**账本事件类型/队列 schema。

硬顶：`supervisor_bundle.py` ≤400、`supervisor_bundle_state.py` ≤400、`supervisor_wake.py` 净增 ≤0（400）。如果某条修复在硬顶内确实放不下，**不要超行**；写 `blocked.md` 说明是哪一条、卡在哪个文件/行数，并提出最小拆分方案，等督导裁决。

## 必须关闭的写集内 P1（逐条，不许只改测试）

1. **F02（入口授权）**：`check_active_dispatch_ledger` 在 `handle_request` 和 `_wrapped_run` 首次调用时必须 `require_present=True`；缺账本、缺该派工、只有 requested 没有 started、已 ended/reconciled、非当前 attempt 或 pin 不符，一律零通道调用。修 C-14 测试夹具：它当前创建新 dispatch 但不追加 requested/started，修完后要补真实启动事件，否则 C-14 不能靠“未启动”通过。
2. **F04（记录一致性）**：在判重、重建、首次领取之前，共用一次“首绑 + rd + rdc + 工作区回执 + 报告”的一致性检查。重点覆盖：首绑和真实报告仍在、`rd`/`rdc`/回执被删（必须 stale、零新增调用）；只有 `rdc` 没有 `rd`（必须 stale，不是普通重复 `E_FIELD_OUT_OF_RANGE`）。
3. **F05（凭证绑定）**：`host_token` 不能是所有请求共用的同一个对象。改成宿主用 `host.key` 对 `(repo_id, task, dispatch_id, run_id, round, request_sha256, at)` 签发的 HMAC 凭证；`produce` 重算并逐字段比对，复制后改摘要/时间必须拒绝。把 `facts_provider` 从生产构造接口收走（生产只走 `_collect_default_facts`；测试需要注入事实时用显式测试专用入口/参数，并在测试里证明生产入口不接受它）。
4. **F08（回滚）**：发布失败时分别恢复 `task.diff` 和 `code-bundle.json`，不要共用一个 `suppress(Exception)` 导致第二条恢复被跳过。首次写入前按与发布相同的规则验证两个旧目标；恢复后回读两份旧字节。补一个“旧 manifest 为多硬链接/不可替换，旧 diff 与新 diff 不同”的回归，断言两份都恢复或明确报告哪份恢复失败。
5. **F10（produce 绕开轮次绑定）**：`produce`/`_produce_with_key` 在发布前必须核对 `rb-*`（同轮同请求摘要）；胜者已绑定、尚未写 `rd` 时，同轮另一份不同摘要的已准入请求不能发布。补 `produce` 与评审入口同轮竞争的用例：败者 stale、胜者清单字节不变、调用总数 1。
6. **F12（虚假 completed）**：只有本次调用拿到成功结果、预期报告路径、发布摘要、材料绑定和最终回执全部验证通过，才写 `rdc-*` 的 `completed`。回调返回 `None`、exit 0 + 空输出、无报告 JSON、报告校验抛 `BundleError`（它继承 `ValueError`）都只能留 claim，不能写 completed。
7. **F11（冷重启正常轮询）**：当前 `_wrapped_proc` 只在 `_process_request` 前恢复；正常回执会让构造器把请求记为已见，`poll_once` 跳过，根本进不去。请在**不修改 `review_channel.py`** 的前提下，尝试在宿主装配入口（`supervisor_wake.py`/`supervisor_bundle.py` 的 hook 安装或 `wrap_execute`）于首次轮询前按持久 `rd`/`rdc`/`admission` 记录做一次恢复。若硬顶/禁写使这一步无法实现，写 `blocked.md`，给出具体行数与最小拆分文件，不要硬塞。

## P2（能顺手关就关，不能则记 note）

- **F13**：`wrap_execute` 启动入口区分“同身份未提交注册（md 有、mreg 无）”与已提交；恢复基线要求 `mreg`。
- **F14**：门禁进程退出后、接受退出码前再核算一次输出目录；补“超额后立即退出”的用例。
- **POSIX 探针**：C-14 的 `ISOLATED_OK` 只在真正执行了文件隔离断言时打印；POSIX 未验证就明确输出“POSIX_ISOLATION_UNPROVEN”或 skip，不许假绿。
- **F16**：已知 `tests/test_supervisor_bundle.py` 未登记在 rev2 writes；本轮不要求改图纸，保留现状并在 `blocked.md`/report 中记 P2。

## 验证与交付

1. 先跑 `python -X utf8 -m unittest tests.test_supervisor_bundle_state -v`，六条 C-12…C-17 全绿；新增反例逐条对应上面 P1。
2. 跑 `python -X utf8 -m unittest tests.test_supervisor_bundle -v`，三条原业务断言保留并通过。
3. 跑你改动的靶向用例；`git diff --check`=0；三个源文件行数符合硬顶；`arch check arch/ARCH-0001.md --root .` 只允许既知 `review_checks.py 1817→1893` 红（0056/T02 WIP）和 planned warnings。
4. 只在全部自证通过后写 `dispatch/DRW-0059/T04/report-r2.md`（不是 `report.md`）；若仍被边界卡住，写 `blocked-r2.md`，不要写 report。
5. 不 commit、不改图纸/账本/PRD/ARCH；把改动留在工作树。
6. 报告里逐条列出 F02/F04/F05/F08/F10/F12/F11 的修复位置与验证命令退出码；F11 若无法做，明确写“未修 + 原因 + 建议拆分”。
