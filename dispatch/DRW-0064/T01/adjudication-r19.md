# DRW-0064/T01 rev3 r19：官方 HostReview 剩余 7 项修复

## 结论

官方 HostReview 报告 `reviews/D-ea318c512ab34623b3461b8a10d14cf4.json`，SHA-256 `c0b2a0cc2088c8cd99c99a9ca808c37908eab745571c5ca6c596e6db1a195731`，receipt completed，review check 通过。结论 **fail**：P1=4、P2=3。

批准一次有界修复续派，逐条修复 F-01–F-07 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `drawing.py` | 图纸豁免最终复核必须重新比较 manual_acs 原始 at 与锁内 gate_at，不能只比 UTC 日期。 |
| F-02 | P1 | `closure.py` | confirm 的锁外预检不得提前拒绝；锁内有效时刻是最终裁决，锁外只准备证据。 |
| F-03 | P1 | `supervisor_loop.py` | 冷启动规划前检查物理账本已存在 ended/reconciled 时，不得重复追加；按可见性延后或确认已结束。 |
| F-04 | P1 | `scripts/ledger_task_event.py` | 生命周期脚本不得直接写 task.completed；拒绝或委托正常完成入口的收据/门禁校验。 |
| F-05 | P2 | AST 门 | 覆盖 `next(stamp for _, stamp in timed)` 等生成式取值后的时间比较。 |
| F-06 | P2 | `closure.py` | 锁内复核不得为缺少缓存结果的 align 验收项重新启动证据命令；缺缓存即阻断或使用锁外结果。 |
| F-07 | P2 | `grant.py` | grant list 捕获 EventTimeError，返回 E_FIELD_OUT_OF_RANGE、/ledger/at 与修法。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖同日回拨、锁外过期、不可见物理终态、脚本 completed 旁路、AST next、锁内命令重跑与 grant CLI 错误。
2. 保留 r6–r18 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-07 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r19.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-ea318c512ab34623b3461b8a10d14cf4.json` 与 receipt completed，review check 通过。
- 当前 bundle `6a6262edde2bc83fcb2aa28b97983bf41a0c1f509f42d76a713f6bcc479e5b6c`，24 路径、undeclared=[]、byte diff 491,535 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
