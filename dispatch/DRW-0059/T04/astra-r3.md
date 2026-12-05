verdict: pass  
P0=0 P1=0 P2=1 P3=0

## Findings

| id | severity | file:line | 问题 | 可执行修法 |
|---|---|---|---|---|
| F16 | P2 | `drawings/DRW-0059.md:856-860`、`tests/test_supervisor_bundle.py` | `tests/test_supervisor_bundle.py` 仍未登记在 rev2 `declarations.writes` | 后续图纸修订补登该测试文件 |

## 核对结果

- **F02 已修**：`check_active_dispatch_ledger` 默认 `require_present=True`，两个生产入口显式传 `True`。缺账本、缺派工、未 started、ended/reconciled、身份不匹配、非当前 attempt/pin 均在通道调用前拒绝。`tests/test_supervisor_bundle_state.py:103-105` 的夹具真实追加 `dispatch.requested` 和 `dispatch.started`。覆盖位于 `:266-353`。
- **F04 已修**：一致性检查位于 `supervisor_bundle_state.py:332-358`，在 `_produce_with_key`、`handle_request`、桥接入口和冷恢复路径的判重、重建、领取前调用。孤立 `rdc`、首绑和报告存在但 `rd`/`rdc`/回执缺失均返回 `E_REVIEW_RECORD_STALE`。测试 `:506-530` 通过公开 `handle_request` 和 `produce` 覆盖，桥接冷恢复路径主要由静态代码核对。
- **F05 已修**：`sign_admit_token`/`verify_admit_token` 在 `supervisor_bundle_state.py:217-222` 将 `host.key` 与 repo、任务、派工、run、round、摘要、时间绑定。三个生产入口均不再接受 `facts_provider`。测试 `:417-451` 覆盖入口拒绝、令牌字段篡改和宿主事实来源。
- **F08 已修**：`backup_publish_targets`/`restore_publish_targets` 在 `supervisor_bundle_state.py:94-112` 分别校验、恢复并逐字节回读两个目标，失败会报告 `rollback_failed`。C-17 `:1036-1077` 使用不同的新旧 diff，并覆盖多硬链接和恢复失败分支。
- **F10 已修**：`_produce_with_key` 在 `supervisor_bundle.py:267-277` 统一绑定 `rb-*`。C-16 `:877-908` 通过 `produce` 与 `handle_request` 竞争验证败者 stale、胜者字节不变、调用一次。
- **F11 已修**：`_wrapped_poll` 位于 `supervisor_bundle.py:344-346`，首次正常 `poll_once` 前执行持久状态恢复，并用实例标记防止重复。C-16 `:764-794` 在新 Python 进程中连续调用两次 `poll_once`，保留回执、恢复两份文件、调用数为零。
- **F12 已修**：`handle_request` 仅在 `supervisor_bundle.py:246-252, 300-303` 的报告、摘要、材料绑定全部验证后写 `completed`。桥接完成写入延后到 `:334-338`。`None`、空输出、无报告、报告校验失败和配置漂移测试位于 `tests/test_supervisor_bundle_state.py:910-961`。
- **F13 已修**：`allow_uncommitted=True` 仅用于 `wrap_execute`，`recover` 要求 `mreg-*`。测试 `:535-552` 覆盖中断重试、重复、冲突和缺失注册标记。
- **F14 已修**：`_run_gate_isolated` 在进程退出后再次核算预算，见 `supervisor_bundle.py:206-212`。立即退出超额用例位于 `tests/test_supervisor_bundle_state.py:1085-1095`，直接测试私有 helper，未完整经过 `produce`。
- **POSIX 探针**：`tests/test_supervisor_bundle_state.py:468-490` 在 POSIX 明确输出并断言 `POSIX_ISOLATION_UNPROVEN`，已消除假绿。POSIX 强隔离本身静态不可证，属于 F06 范围。

## OUT_OF_SCOPE

- F03：worker 身份与宿主密钥隔离及可信状态整体回滚检测，部署保证静态不可证。
- F06：POSIX 模式位和 Windows ACL 的强隔离，部署身份相关，静态不可证。
- F09：消费者首次打开清单后的路径读取边界，受 `review*.py` 禁写和 `done_when.fail` 约束排除。
- F16：测试文件未登记，作为 P2 记录，不影响 verdict。

## 测试证据范围

- C-12：真实账本、公开 `handle_request`、桥接处理，覆盖真实 requested+started。
- C-13：真实冷桥无 producer，覆盖零通道调用。
- C-14：公开入口、令牌篡改、`facts_provider` 拒绝、状态回滚。
- C-15：公开 `produce` 覆盖基线、图纸 pin、配置和账本变化。
- C-16：真实桥接、新进程 `poll_once`、竞争、完成回执。
- C-17：真实门禁子进程、发布回滚和硬链接分支。F14 的立即退出预算例外是私有 helper 直测。

## 工作树核对

- 当前修改的已跟踪文件为 `src/codist/supervisor_bundle.py`、`src/codist/supervisor_bundle_state.py`、`src/codist/supervisor_wake.py`、`tests/test_supervisor_bundle.py`。
- 未跟踪文件包含 `tests/test_supervisor_bundle_state.py` 及 T04 的评审、回执和报告文件。
- 三个源文件当前行数为 `399 / 399 / 400`，`supervisor_wake.py` 相对 HEAD 净增为零。
- `tests/test_supervisor_bundle.py` 的三条原业务测试仍保留，方法位于 `:187`、`:624`、`:877`。
- 直接运行 `git diff --name-only` 在当前托管工作树返回 Git 的 work-tree 错误，本核对使用 `git ls-files -m` 与 `git ls-files -o --exclude-standard` 完成。未运行测试套件。