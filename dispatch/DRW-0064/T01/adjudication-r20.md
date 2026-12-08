# DRW-0064/T01 rev3 r20：官方 HostReview 剩余 7 项修复

## 结论

官方 HostReview 报告 `reviews/D-b1ceccb9b73f402396042d3c63d1c593.json`，SHA-256 `1f33b1292bc0a8c24cb79d7cd7ffbc678471ab7a7abf40ed4d6ec74fc036061c`，receipt completed，review check 通过。结论 **fail**：P1=4、P2=3。

批准一次有界修复续派，逐条修复 F-01–F-07 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `supervisor_wake.py` | 常驻任务激活的漂移/风险关闭判断与追加共用锁内 gate_time，不得用 tick at。 |
| F-02 | P1 | `closure.py` | 普通人工 AC 的 verified 记录必须满足 at <= 锁内提交时刻，不能只比日期/due。 |
| F-04 | P1 | `closure.py` | confirm 预检发现 open P1/P2 时，先锁内判豁免/阻断，再决定是否运行证据命令。 |
| F-06 | P1 | `scripts/ledger_task_event.py` | 脚本不得直接写 task.activated；拒绝或委托权威任务选择/依赖/预算入口。 |
| F-03 | P2 | AST 门 | 覆盖普通时间列表/推导式的元素绑定，保留 seq 列表负对照。 |
| F-05 | P2 | `supervisor_wake.py` | reviewing 阶段 P1 豁免到期应返回带 target/report_path 的 repair 唤醒，不得无目标 WAKE_INVALID。 |
| F-07 | P2 | `activation.py` | 消除 activation → ledger_view → dispatch → activation 顶层导入环，保持依赖方向。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖锁内风险关闭、人工 AC 未来记录、评审债证据门、脚本激活旁路、AST 普通列表、repair 唤醒与导入环。
2. 保留 r6–r19 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-07 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r20.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-b1ceccb9b73f402396042d3c63d1c593.json` 与 receipt completed，review check 通过。
- 当前 bundle `c271cf298dce6bcf9a0e8c4382bd6a0801d7c65021d803432525375910cb4b46`，24 路径、undeclared=[]、byte diff 517,711 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
