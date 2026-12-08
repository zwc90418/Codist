# DRW-0064/T01 方案 A 补齐裁决（r2）

## 结论

方案 A 首轮草稿保留，不撤回、不受理、不跑官方 HostReview。只派一次有界补齐修复：迁移 C-06 中一个与连续可见前缀冲突的旧子用例，并补全调查 §8.1 要求的“生产写入口 × 四种时序”矩阵。AC-236、C-01–C-08、D-3 的 38 项封闭集、写集与行数纪律不变。

当前派工 `D-4bf49b8f6791464a98b7e20f3dd19923` / run `6bf3dec657394612a55055a2d0d5311d` 已由督导核验信封并官方补记 `dispatch.ended seq=2004`，outcome=`returned`、exit_code=0、terminal_state=`propose_pending`。

## 调查尝试与证据边界

- agy Carbon/high 只读审计 job `pwsh-cf5bdbbcd8b64008` 30 分钟超时，exit 3，仅 354 B 部分输出，无调查正文。
- Claude Code `claude-fable-5-2/high` 只读后备 job `pwsh-04e204eb8ae94e4b` 运行 55 turns 后因 API 403 额度不足退出，`is_error=true`，无调查正文。
- 两个通道均未产出可采信结论，因此本裁决不把任何未完成调查当作 GO；只采用当前已实测证据：C-06 原始输出、`closed-risk-cutoff.out`、`structural-current.out`、`gate-results.json`、`d3-compat-check.json` 与源码走读。

## R-1：C-06 风险关闭子用例迁移

**裁决：这是旧测试断言与现行连续可见前缀契约冲突，不是生产回归。允许迁移，且只允许改该子用例。**

- 文件 `tests/test_supervisor_resume.py` 已在 DRW-0064/T01 注册写集内；不需要升图。
- 方法 `test_no_drift_check_allows_filtered_non_contiguous_subsequence_and_rejects_gap_drift` 保留，C-06 仍为 90 个测试方法，一个不少、不 skip、不 expectedFailure。
- `gap_open_risk_note_rejected_and_closed_risk_note_allowed` 子用例改为同一夹具上的两个观测点：
  1. 较早截止点 `t2 + 1s`：隐藏的 `note.recorded` 风险与隐藏的 `note.closed` 均不可见；`_task_event("task.completed", ...)` 必须抛出 `relevant ledger drift`，账本与 HEAD 字节不变，完成事件为零。
  2. 较晚截止点 `ahead_iso`（`t2 + 4s`）：风险关闭已进入连续可见前缀；同一 `task.completed` 必须成功，且恰好追加一次。
- 其它两个子用例 `gap_relevant_drift_rejected_even_when_tail_matches` 与前置无关空隙放行逐字保留；不得借迁移删安全断言或改夹具语义。

## R-2：完整写入口 × 四时序矩阵

**裁决：当前矩阵不满足完工判据，必须补齐。**

- 现有 `test_write_paths_share_gate_view_invariants` 只直接验证 `Ledger.gate_view`，不能证明各生产写入口都满足同一契约。
- 在 `tests/test_ledger_time_view.py` 中将矩阵改为表驱动：行覆盖调查 §8.1 点名的入口族，至少包括 `supervisor_wake`（消费终态、静默回收、超时回收、完成、评审登记、受理、任务激活、派工启动）、`supervisor_loop`（启动对账）、`supervisor`（裁决、收敛门两个入口）、`supervisor_adhoc`（启动、两种收尾）、`supervisor_preview`（自定义派工）、`dispatch`（请求、结束、延后）、`closure`（confirm）、`drawing`（注册、关图、登记豁免）。
- 每个登记行必须覆盖四列：生效后墙钟回拨、生效前历史屏障、同一截止点重入、锁外准备期间另一写者推进账本头。
- 每格至少断言：锁内读钟至多一次且锁外零次；门时等于成功追加事件的 `at`；被拒时账本与 HEAD 字节不变；重入时零追加、无暂停包、不重复运行门禁。
- `_LEDGER_WRITE_SITES` 与 `_LEDGER_TIME_SITES` 的精确登记集合继续完全相等并钉死数量；不得用合成占位行冒充真实入口覆盖。若某入口无法在现有写集内真实驱动，必须列出精确阻塞并 `propose_pending`，不得伪造覆盖。

## R-3：生产改动范围与保留项

- 保留当前 `classify_suffix`、`Ledger.gate_view`、统一 `_verify_no_drift_check`、启动对账与恢复投影草稿。
- 生产文件只准改调查 §7 列出的现有文件；测试只准改 `tests/test_ledger_time_view.py` 与本裁决授权的 `tests/test_supervisor_resume.py` 子用例。
- 不新建模块，不改禁改路径，不把多语句塞进一行，不搬去无关模块；已封顶文件净增 ≤0，`ledger_store.py` ≤423，单函数 ≤150。
- 不改 AC-236、C-01–C-08 命令或预期退出码；C-01 继续保留同任务真实实施前红测。
- D-3 四组必须仍精确为 38 项，任何新增、消失或变化即阻断；不得改 5 项已登记测试迁移债所在文件。
- worker 不请求宿主评审、不写 Git、不手改账本/注册表/图纸机器块/正式报告。

## 验收清单

1. C-01 退出 1；C-02–C-08 全部退出 0，C-06 输出 `Ran 90 tests`。
2. `test_write_paths_share_gate_view_invariants`、`test_hidden_own_write_defers_on_reentry`、`test_hidden_facts_never_unblock`、`test_every_ledger_write_site_is_registered`、`test_event_time_sources_are_registered` 全部通过。
3. D-3 四组逐项匹配 38 项；`arch check`、行数门、denylist 与保护对象指纹全部通过。
4. 保存真实输出与 `repair-post-investigation-r2.md`；若矩阵仍不闭合，停止并写精确缺口，不得弱化判据。

## 止损与班次终点

- 本补齐修复全绿后，由督导只跑一次官方 HostReview；仍按调查 §9.3 处理，不再逐条开修复轮。
- 操作员已指定：T01 正式 `task.accepted` 并完成强制 GitHub 同步后停止；不派 T02、不继续 M10B。
