# DRW-0064/T01 rev3 r14：官方 HostReview 剩余 7 项修复

## 结论

官方 HostReview 报告 `reviews/D-6ec838bcaeba4dd48e2113fdbcac75e2.json`，SHA-256 `15c72d481204d1ab9776e2e80a75d20db46f94669bfda92776b737f8f7a95617`，receipt completed，review check 通过。结论 **fail**：P1=4、P2=3。

批准一次有界修复续派，逐条修复 F-01–F-07 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `supervisor_wake.py` | 常驻信封时长/到期判断与 ended 追加共用锁内 gate_time，回拨时不得把 120 秒写成 0 秒。 |
| F-02 | P1 | `supervisor.py` | 收敛门与 task.blocked 追加共用锁内有效时刻，不得重复阻塞已阻塞任务。 |
| F-03 | P1 | `evidence_waiver.py` | 里程碑豁免候选必须来自可见前缀，禁止采用 seq 不可见的历史豁免。 |
| F-04 | P1 | `supervisor_adhoc.py` | AdhocDispatcher/AdhocDrainCoordinator 必须把 now_fn 注入 Ledger clock_source，不能回落系统时钟。 |
| F-05 | P2 | `dispatch.py` | activate CLI 捕获 EventTimeError，返回 E_FIELD_OUT_OF_RANGE、/ledger/at、退出 2。 |
| F-06 | P2 | AST 门 | 覆盖 `.timestamp()` 等 Unix 时间戳转换后的比较，补正反例。 |
| F-07 | P2 | `supervisor_wake.py` | 准备失败不得删除同名已有 inflight 元数据；保留原字节供冷启动恢复。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖锁内回拨、重复阻塞、可见前缀、注入时钟、CLI 错误、AST 转换与既有 inflight 保留。
2. 保留 r6–r13 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-07 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r14.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-6ec838bcaeba4dd48e2113fdbcac75e2.json` 与 receipt completed，review check 通过。
- 当前 bundle `a998c4ac2908dfbd02cee8210b29983bfca36580e1b14e682e15af4000a5c913`，24 路径、undeclared=[]、byte diff 302,291 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
