# DRW-0064/T01 恢复时间契约与并发边界独立调查

角色：独立只读调查 worker。使用 Claude Code，模型 `claude-fable-5-2`，思考强度 high。不得修改生产代码、测试、账本、注册表、图纸、评审报告、运行状态或 Git；不得运行测试或命令，不得启动嵌套 agent。唯一允许写入的文件是 `dispatch/M10/investigation-t01-time-contract-concurrency.md`。

## 背景

DRW-0064 rev3 / T01 实施 REQ-210 / AC-236：锁内单调有效时间、连续可见前缀、九类消费者、AST 单一所有者、恢复不变性。已注册权威：

- `prd/PRD-0001.md` REQ-210 / AC-236。
- `drawings/DRW-0064.md` rev3，尤其 D-03、C-05、C-06、W-01/W-04。
- `dispatch/M10/design-m10c-foundation.md` §4.2–4.3。
- `dispatch/DRW-0064/T01/adjudication-r4.md` 与 `adjudication-r5.md`：旧测试中凡依赖未来后缀提前可见或 `commit_time > observed_at` 的断言，迁移为同夹具较早/较晚观测点；所有 90 个 C-06 方法保留，安全断言不得削弱。

当前工作树保留 worker 的未完成草稿。C-06 原命令输出 `run/workers/d0f2261c99c14787b4b225def0afbf2a/recovery-migration-diagnostic.out`：90 tests，51 failures / 3 errors。worker 因无时区历史记录契约冲突发布 `propose_pending`，没有撤回草稿。

## 调查问题

请先读上述权威、r4/r5 裁决、`dispatch/DRW-0064/T01/blocked.md` 最后一段、完整诊断输出，再读当前草稿与相关测试。重点回答：

1. **失败分类**：把 51 failures / 3 errors 分为三类：A=r5 已授权的旧时间断言迁移；B=真实实现缺陷；C=权威之间仍存在冲突、需要督导再裁决。给出每类代表 test 名与 file:line，不要只列总数。
2. **可见前缀与物理并发边界**：当前草稿让 `commit_time` 恒返回 `observed_at`，并让 authority 只消费可见前缀。分析未来 `proposal.decided(denied)`、未来任务切换、未来后继 dispatch 在“读钟后、持锁提交前”进入物理账本时，是否仍能零 appended 地拒绝过期批准。现有 `test_initial_approval_sees_denial_committed_after_its_clock_read`、`test_same_drawing_task_switch_rejects_stale_terminal_approval`、`test_direct_plan_rejects_premature_clock_before_terminal_chain` 等安全反例能否迁移？若不能，给出最小安全设计：语义折叠用可见前缀，物理头/CAS/锁内重读如何保留冲突检测，且不重新引入未来事实提前可见。
3. **无时区历史记录**：design §4.2 要求 `now=None` 也校验时区；旧公开 API 测试要求无时区记录原样返回；旧普通裁决测试要求忽略中段/链尾无时区记录并成功，终态恢复测试又要求拒绝。推荐统一契约，特别说明首次提交、提交后追加无时区记录后的幂等重放、零追加拒绝与错误码/路径。哪些旧断言应迁移，哪些实现必须修。
4. **公开 API 兼容**：诊断显示错误消息从 `ledger event timestamp must include timezone` 变为 `ledger timestamp must include a time zone offset`，以及 supervisor 启动路径未把 `ValueError` 转成既有结构化错误。给出必须保留的错误类型、码、消息、path 清单与最小修法。
5. **恢复投影正确性**：当前 `_anchor_seq` 简化为最后一条、删除 `task_exclusions` 后，哪些因果回归仍真实有效、哪些只是未来可见性口径变化？是否存在会错绑裸短标识、漏掉必要 reopen/preemptor 或误纳未来事实的实现缺陷？
6. **可执行修补计划**：在 T01 现有 53 条写集、已封顶文件净增 ≤0、新模块 ≤400 行、单函数 ≤150 行内，给出最小文件级修补顺序、必须保留/新增的测试、建议验证命令。不得建议放宽 AC-236、删 case、skip/expectedFailure、force 后门或改 T01 禁改文件。

## 输出

直接写完整中文报告到 `dispatch/M10/investigation-t01-time-contract-concurrency.md`，结构：结论（200 字内）→ 证据（file:line）→ 失败分类表 → 根因链 → 推荐方案 A/B 与推荐 → 文件级修补计划 → 验证方法 → 风险与不做事项。完成后结束，不要启动宿主 Goal 或自循环。
