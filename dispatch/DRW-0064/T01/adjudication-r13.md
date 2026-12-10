# DRW-0064/T01 rev3 r13：官方 HostReview 剩余 5 项修复

## 结论

官方 HostReview 报告 `reviews/D-e502bdb462ef42f9a0d4bc06db1489e8.json`，SHA-256 `bec2450375f7e741855ee420b53b6da29fcfd60f2021b7a573375452aae5d2cd`，标准 receipt completed，review check 通过。结论 **fail**：P1=4、P2=1。

批准一次有界修复续派，逐条修复 F-01–F-05 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `supervisor_wake.py` | 常驻验收在追加前用同一锁的 gate_time 复核豁免/P2 交接，不得按 tick at 放行后按有效时间追加。 |
| F-02 | P1 | `evidence_waiver.py` | 历史性质评审授权窗口按该 review seq 的前缀有效时间判断，不得用倒序原始 at。 |
| F-03 | P1 | `review.py` + AST 门 | `argue_overdue` 的超期天数与争议事件筛选必须基于可见前缀有效时间；AST 门覆盖 `.days` 等派生比较。 |
| F-04 | P1 | `supervisor_wake.py` | requested 写盘后 fsync 失败时，清理前检查实际段尾；无法确认未持久化则保留恢复材料。 |
| F-05 | P2 | `scripts/ledger_task_event.py` | 生效后遇历史无时区事件时捕获 EventTimeError，返回结构化错误码/路径/修法，不得裸抛。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖锁内到期、历史逆序、AST 派生比较、fsync 部分写入与 CLI 错误面。
2. 保留 r6–r12 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-05 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r13.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-e502bdb462ef42f9a0d4bc06db1489e8.json` 与 `review-result-1.json` 均 completed，review check 通过。
- 当前 bundle `a62243bad36f71ce11699a80f34895e5c47b06410a7fb3db2b192d86dc7724f6`，24 路径、undeclared=[]、byte diff 276,618 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
