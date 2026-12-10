# DRW-0064/T01 rev3 r10：验收评审剩余 7 项修复

## 结论

绑定最新 dispatch 的正式 astra 验收评审已通过 `review check`。报告 `reviews/D-849de44623654df896dcbf4eeb9c9156.json`，SHA-256 `af3b6974e93277471556272ad389fb2feb7714571e2df05f1086473d8d1d78e8`，结论 **fail**：P1=5、P2=2。

批准一次有界修复续派，逐条修复 F-01–F-07 并补回归；不请求宿主评审，督导将重建 bundle 并运行绑定下一 dispatch 的验收评审。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `supervisor_adhoc.py` | 只读/写入收尾不得向生效后写者传显式 ended at；使用 `legacy_stamp` 或锁内有效时间。 |
| F-02 | P1 | `worker.py` | 完成信封耗时不得用墙钟终点减账本有效起点产生负值；与有效时间语义一致并保留下游非负契约。 |
| F-03 | P1 | `scripts/ledger_task_event.py` | 生命周期脚本不得直接追加 `drawing.activated` 绕过注册/版本/重复激活检查；拒绝或委托正式激活服务。 |
| F-04 | P1 | `supervisor_authority.py` | PRD 授权到期必须绑定当前 PRD 对象与版本，不能被同 authorization 的另一条有效 grant 掩盖。 |
| F-05 | P1 | `drawing.py` | 证据豁免 HostRun 的 eval_day 必须与账本有效日期一致，不能墙钟日期与有效日期跨日分裂。 |
| F-06 | P2 | `review.py` | `review.argue` 与 CLI 不得把显式空字符串 at 转成 None；保留输入以便生效后拒绝。 |
| F-07 | P2 | `supervisor_wake.py` | 门禁拒绝时清理本轮预创建的 run 目录、inflight 与 managed dispatch 登记，或延迟到门禁通过后创建；同 run_id 必须可重试。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖生效前兼容与生效后拒绝/成功路径。
2. 保留 r6–r9 的连续可见前缀、物理后缀否决、锁内门时/盖章、无时区严格拒绝、journal 恢复与公开错误面。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门或改判据求绿。
4. 复跑 C-01–C-08、F-01–F-07 定向测试与相关 adhoc/worker/activation/authority/waiver/review/wake 兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r10.md`，列每条 finding 的 file:line、修法、测试与退出码。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告；不请求宿主评审。

## 证据

- 验收报告 `reviews/D-849de44623654df896dcbf4eeb9c9156.json` 已通过官方 `codist.review check`。
- 当前 bundle `fb9e8257…59fa`，24 路径、`undeclared=[]`、`tests.exit=0`、`arch_check.exit=0`。
- 归一化验收 diff 179,931 B，SHA-256 `83b05c8597858877927c1f5c488adb920ff9f48251922cb92d03c194f25c0ccc`。

## 后续

修复后仍须真实 astra 验收评审与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
