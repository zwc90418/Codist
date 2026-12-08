# T02 最终 @2 新 P1 定向调查：过滤视图头哈希、双 continue 与裁决字段一致性

你是只读调查 worker。不要修改仓库、账本、注册表、图纸、评审报告或运行状态；只把完整报告写到 `dispatch/M10/investigation-t02-last-p1.md`。中文，结论先行，附 file:line 与可复核事实；可仅在仓外临时目录动态复现。

## 背景

- T02 最终累计包 `0068416e…` 的官方 @2 `D-3c5e61262cf9448c88a26bd922a4a056` 结论 fail。
- P1：
  - F-01：`supervisor.py:127` 按 tick 时点过滤事件，`supervisor_wake.py:164` 取过滤视图末条哈希；`worker.py:249/309` 的 `PreparedRun.head_hash` 来自完整账本。合法批准后追加 `t0+4s` 无关事件，下一 tick 误报账本变化并停机。
  - F-02：同一 dispatch 区间出现两条同任务 `continue` A/B，批准终态再单独裁决 A 后，B 成为唯一候选并被 `terminal_signal_history` 移除，导致未独立裁决的 B 被自动放行。
- P2 F-03：`supervisor_authority.py:372` summary 优先取 `verdict`，`:384` 终态载荷取 `proposal_decision`，相反字段导致决定与审计理由矛盾。
- F-04/F-05 为已披露必要接线范围（REQ-161），不构成本次代码问题。
- 当前五文件冻结，T02 已派工 frozen；生产文件 ≤400 行，`supervisor_resume.py` 当前 399 行。

## 必读

- `reviews/D-3c5e61262cf9448c88a26bd922a4a056.json`
- `reviews/D-eb4c080d63f44cdf86853c1a3148eff0.json`
- `dispatch/DRW-0059/T02/adjudication-final.md`
- `dispatch/M10/investigation-t02-final-p1.md`
- `src/codist/supervisor_resume.py`
- `src/codist/supervisor_wake.py`
- `src/codist/supervisor_authority.py`
- `src/codist/supervisor.py`
- `src/codist/worker.py`（只读，禁止修改）
- `tests/test_supervisor_resume.py`

## 调查任务

1. 动态复现 F-01/F-02/F-03，判定真伪与最小修复。
2. F-01：比较“过滤视图哈希 vs 完整账本哈希”的正确契约。能否在 T02 五文件内让准备阶段使用与折叠一致的可见视图，或让唤醒比较完整账本头但排除未来事件？评估 `PreparedRun.head_hash` 的消费者与不可越界修改 `worker.py` 的约束。
3. F-02：双 continue 的归属歧义应如何在终态形成时冻结？比较“候选数必须为 1 才允许折抵”与“记录终态形成时候选集合”的方案，保证单独裁决 A 后 B 不被吞。
4. F-03：统一 summary 与实际 decision 的来源，明确 `verdict`/`proposal_decision` 冲突时拒绝或采用单一权威。
5. 检查三条是否同根、是否还有第四个同类边界；给出有界结论。
6. 给出最小写集、行数预算与测试矩阵；`supervisor_resume.py` 已 399 行，必须明确如何净增 ≤1 行或等行压缩，不得改 state/worker/图纸/账本。
7. 明确修复后仍需重建累计包并正式 @2；给出 go/no-go，不得无条件放行。

## 输出格式

- `结论`
- `逐项事实链与动态复现`
- `方案对比`
- `最小修复设计`
- `测试矩阵与写集`
- `go/no-go 与残余风险`
