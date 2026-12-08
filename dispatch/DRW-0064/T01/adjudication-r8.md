# DRW-0064/T01 rev3 r8：正式 astra @1 fail 修复派工

## 结论

真实 `gpt-6.2-astra/high` 只读评审已完成并通过官方 `review check`。正式报告 `reviews/D-214306301b024832bbbf64de2ecb6d7d.json`，SHA-256 `9dfaee92213de8a7872899fdad3ddc3cac6ce57dd303d9d105765caf7361eb8c`，结论 **fail**：P1=7、P2=3。

评审使用归一化 CRLF/LF 的 125KB 语义 diff，正式 code bundle 字节绑定不变；宿主通道的 1MiB 输入上限已确认，不再重试同一超限输入。批准一次有界修复续派，修完 F-01–F-10 后由督导重建 bundle 并运行归一化 delta @2。本裁决不是受理。

## 必须修复

| ID | 级别 | 位置 | 要求 |
|---|---|---|---|
| F-01 | P1 | `dispatch.py` | 派工豁免/影响门必须在持锁有效时刻复核，不能用锁外 `requested_at` 放行后按 effective_at 盖章。 |
| F-02 | P1 | `dispatch.py` | runner 结束预算与 ended 追加使用同一有效时刻；时钟回退不得产生负时长或遗留不可重试的在途轮次。 |
| F-03 | P1 | `supervisor_authority.py` | PRD 代签匹配授权时按裁决有效时刻检查 `expires_at`，过期 grant 不得放行。 |
| F-04 | P1 | `supervisor.py` | pending 拒绝裁决恢复不得无条件 replan；原本拒绝的计划应能完成原拒绝事件，批准失效才 replan。 |
| F-05 | P1 | `supervisor.py` | 多事件裁决部分落账后恢复，补写事件必须与 journal 计划时刻一致，幂等重放不得冲突。 |
| F-06 | P1 | `drawing.py` | 带豁免关图的锁内核验使用本事务 `gate_at`/effective_at，不得重新读墙钟。 |
| F-07 | P1 | `dispatch.py` | 生效后 `codist.dispatch activate` 必须有可成功参数组合；由激活服务按生效边界决定是否需要显式 at。 |
| F-08 | P2 | `submit.py` | 评审请求幂等重试返回旧记录前也必须校验显式 at 参数，不能绕过生效后拒绝规则。 |
| F-09 | P2 | `tests/test_ledger_time_view.py` | AST 单所有者门覆盖 `scripts/ledger_task_event.py` 等生产脚本，并补反例。 |
| F-10 | P2 | `tests/test_ledger_time_view.py` | 全账本回放收口摘要必须与独立保存的改动前规范字节比较，不能用同一实现两侧自证。 |

## 执行要求

1. 逐条修 F-01–F-10，并为每条补真实回归测试；不得改正式评审报告或删 finding。
2. 保留 r6 的连续可见前缀、物理后缀否决、锁内门时/盖章、无时区严格拒绝、负向绑定与公开错误面。
3. 不修改 T01 禁改路径，不写 Git，不手改账本/注册表/图纸机器块。
4. 不请求宿主评审：同一超限 diff 会再次失败。督导将在修复后重建 code bundle，并用归一化 delta 管线跑真实 astra @2。
5. 复跑 C-01–C-08 与 finding 对应定向测试，保存真实输出；写 `dispatch/DRW-0064/T01/repair-r8.md`，列每条 finding 的 file:line、修法、测试与退出码。
6. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门或改判据求绿。

## 证据

- 正式报告 `reviews/D-214306301b024832bbbf64de2ecb6d7d.json` 已通过 `codist.review check`。
- 归一化 diff `dispatch/DRW-0064/T01/run/task.normalized.diff` 仅用于评审输入，SHA-256 见运行记录；正式 bundle `5803f907…1438` 仍逐字节绑定当前 23 个文件。
- 宿主原始失败原因：`Input exceeds the maximum length`；原始 byte diff 1,167,055 B，归一化语义 diff 125,624 B。

## 后续

修复后仍须独立 astra @2 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
