# DRW-0059/T05 r4 督导只读调查：三项 P1 与收敛根治

> 角色：督导本人只读调查。操作员 2026-12-05 明确“调查worker额度已经全控，只能你亲自调查”，故未再派调查 worker。未修改仓库生产代码、测试、账本、注册表、图纸或正式报告；动态复现与候选原型均在仓外临时目录。

## 结论

正式报告 `reviews/D-8b7f8c5f6682402aa3db3314671dafb8.json`（SHA-256 `04dd33e516eee78b7eaf9672b4e3f26958657c4332fb0e4e509623d57ac50cf3`）的 F-01/F-02/F-03 均属实，严重度维持 P1。当前字节 no-go；仓外最小原型修复后 go（附条件）。

| 发现 | 当前字节复现 | 原型结果 |
|---|---|---|
| F-01 常驻批准后仍暂停已消费提案 | 实际返回 `propose_pending` | 返回 None，不再重复暂停 |
| F-02 关闭前图使原图恢复活跃却遗漏因果 | 因果集缺 B close，commit 停在 t0 | 纳入 B close，commit 后移到 t+3 |
| F-03 常驻验收使用未来 finding 裁决 | `_advance` 收到物理全量事件；未来裁决可清争议 | `_advance` 只收到 tick 可见事件 |

多轮不收敛根因不是单点代码质量，而是**常驻/冷启动双路径与物理/可见双投影各自演化**：r2 修未来风险时只把信号切成可见视图，r3 修信号优先级时又把 disposition 与验收仍留在物理全量，导致同一时点两条路径结论分裂。候选修复把 `_terminal` 的 disposition、信号消费与 `_advance` 统一到同一可见视图，并让已批准终态与冷启动共用 `terminal_signal_history`；这是根治接缝，而非再加特例。

## 1. F-01：常驻路径重复报告已消费的 worker 提案

- `supervisor_wake.py:257` 的 `_finish_terminal` 传入按 at 过滤的 `signal_events`。
- `_terminal:269` 从物理 `events` 折出合法 `granted`，但 `:270` 仍把未消费 continue 的可见视图交给 `_dispatch_signal`，在 `:271` 的 granted 提前返回之前先写 `propose_pending`。
- 冷启动 `:132` 对 approved disposition 使用 `terminal_signal_history`， consume 唯一可归属 continue，因此不会重复暂停。
- 仓外复现：fake worker 只提一个 continue；`_consume` 写入 ended 后立即提交合法六维批准；常驻 tick 实际返回 `{'action':'wake','trigger':'propose_pending'}`，完整 fold 已为 `granted`。

**修复**：`_terminal` 先从可见视图计算 disposition；approved 时信号视图使用 `terminal_signal_history(visible, requested, ended)`，与冷启动一致。独立 repair/fix-only 仍保留在 signal history，不会被吞。

## 2. F-02：B 关闭使 A 恢复活跃的因果遗漏

- `deferred_resume.DrawingContext._active_event` 按激活倒序选择首张未关闭图。A 激活后 B 激活，B 在请求前关闭，物理请求归属 A。
- `_causal_scope_seqs:199-203` 在 req_seq 只 include 当前 active A；B 的 close 被存入 `states` 但未 include。
- 若 B close 时间为 t+3、请求/start/end 为 t，`terminal_commit_time` 停在 t；按 t 过滤后 active 仍是 B，同一请求无法归属 A，合法批准被拒。
- 仓外函数级复现：因果集实际 `{1,2,3,7,8,9}`，缺 seq6 的 B close；commit time 为 t0 而非 t+3。

**修复**：请求到达时，除目标图外，include 所有“激活序号晚于目标图当前激活”的图纸状态。这些图当时必然已关闭/重开，否则目标图不可能是 active；其激活、注册与关闭事实共同解释请求归属。激活早于目标的图不纳入，避免无关历史抬高时点。

## 3. F-03：常驻验收使用未来 finding 裁决

- r2 已把风险/提案信号改为可见视图，但 `_terminal:273` 仍把物理 `events` 交给 `_advance`。
- `_classify_findings` 的 `_finding_disputes` 消费传入集合的全部 `finding.adjudicated`，不按 at 过滤；未来但 report_sha256/fid 匹配的 accepted 裁决可清除当前争议。
- 仓外函数级复现：visible 仅 disputed 时返回 `argued=['F-01: disputed']`；加入 t+3 的 future accepted 后返回空。常驻路径复现同时证明 `_advance` 收到包含 future note 的物理全量事件。
- 此前 P3 被正式评审升为 P1，原因是它可直接改变验收分类，不只是诊断差异；本轮必须修。

**修复**：`_terminal` 将同一 `visible` 交给 `_advance`。物理头并发保护不变：`_verify_no_drift_check` 仍读完整物理账本，按 seq 校验可见历史未分叉，并拒绝相关缺口/尾部漂移。

## 4. 候选原型与验证

仓外原型仅改两个生产文件：

- `supervisor_resume.py` 400→400：请求时 include 晚于目标激活的图纸状态；一行等形压缩抵消新增行。
- `supervisor_wake.py` 400→399：`_terminal` 统一 visible disposition、approved signal history 与 `_advance`；`_consume` 两行等形压缩。
- `supervisor.py`、`supervisor_authority.py` 零改动。

验证结果：

1. 当前字节 4 项定向复现中 3 项失败，原型 4/4 通过。
2. 原型 98 项收敛套件（95 项聚焦中替换 1 条错误物理视图契约，加 4 项新回归）通过；原错误契约测试改为断言 `_advance` 只收可见事件，物理头保护由既有 no-drift 测试继续覆盖。
3. `test_supervisor_wake` 当前与原型均 30 项中 25 fail/2 error，失败标签逐个一致；`test_three_triggers` 通过。既有红为 inbox 缺失与 host admission 夹具问题，added=0。
4. 两个原型模块 `py_compile` 通过，行数 400/399。

## 5. 有界同根排查

- 终态信号：常驻与冷启动现共用 visible + terminal_signal_history；未来 note.closed/proposal.decided 仍不可见。
- 图纸归属：请求前晚于目标激活的图状态纳入；请求后 drawing/task/preemptor 变化原有因果分支保留。
- 验收分类：`_advance` 与 `_classify_findings` 只消费可见事件；物理头复核仍 fail-closed。
- 未发现必须同轮修复的第四处真实缺陷。人工任务切换旧终态无法裁决、`_advance` 相关未来事件在物理漂移复核中的停机语义属既有边界，不扩范围。

## 6. Go/No-Go 与残余风险

**Conditional GO**：允许按上述两文件最小修复派 r4 施工轮；必须补 3 个 P1 正反回归、替换错误物理视图测试，并由督导复跑、重建五文件累计包、正式 astra @2 P0/P1=0 后受理。

**硬止损**：r4 正式 @2 若再出现任何新 P1，停止继续补丁链，转架构/图纸层重新裁定，不再以同五文件小修反复消耗轮次。

残余风险：

1. 候选修复改变常驻 `_advance` 输入契约，必须同步修改现有错误测试，不能保留物理全量断言。
2. B 关闭因果按激活顺序纳入，依赖 `DrawingContext` 的激活倒序语义；新增回归需覆盖“B 激活早于 A 不得纳入”的精度反例。
3. 正式评审仍可能发现人工任务切换无法裁决的 P3；该债已登记，不豁免 P1。

## 7. 附记：terminal.json 四键导致 notifier 崩溃

正式收尾 run `e429d431f85c4b8e991aa2e99c6401dd` 的 terminal.json 含 `dispatch_id/run_id/terminal_state/proposal` 四键；`worker_notifier.declared_pause:69` 要求恰好三键，因此 orchestrator 抛 `NotificationInputError`。正式报告已完成，派工已由官方 startup reconciliation seq1824 置为 `dispatch.reconciled / supervisor_interrupted`，无残留进程。

这是 worker 未遵守 terminal 精确契约，不是受理安全漏洞。后续 repair guidance 必须明确：terminal.json 只允许三键，proposal 写在 report.md，不写 terminal.json。done 通过轮不创建 terminal.json。
