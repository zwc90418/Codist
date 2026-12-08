# DRW-0064/T01 rev3 r12：官方 HostReview 剩余 8 项修复

## 结论

官方 HostReview 已成功完成并生成标准 receipt。报告 `reviews/D-17d147231e6a4f17ac88fca5fe78935d.json`，SHA-256 `bad13bf05c645be958a6375b869672f740d65f067ccdf6daaf6841bbc665fce3`，`review-result-1.json` 为 completed。结论 **fail**：P1=3、P2=5。

批准一次有界修复续派，逐条修复 F-01–F-08 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `supervisor_loop.py` | 冷启动恢复的到期判断与 ended 盖章共用同一锁内有效时刻，不得把 120 秒信封写成 0 秒。 |
| F-02 | P1 | `scripts/ledger_task_event.py` | 生命周期脚本不得直接写 `task.accepted`；拒绝或委托 `submit.accept_code` 的完整评审/收据门。 |
| F-03 | P1 | `supervisor.py` | 新裁决不得在锁外调用 `clock.utc_now()` 或注入写者时钟；租约预检与写者时钟彻底分离。 |
| F-04 | P2 | `supervisor_authority.py` | 按 grant 序号撤销不得把共享 authorization 全局加入 revoked；另一张图的同授权 grant 仍有效。 |
| F-05 | P2 | `supervisor_adhoc.py` | 生效前保留探测后读钟与倒序拒绝；生效后才使用请求/锁内有效时刻，不得把探测耗时计入 worker。 |
| F-06 | P2 | `supervisor_wake.py` | 首次 requested 持久化前不得 pop 清理回调；失败后同 PreparedRun/run_id 可重试。 |
| F-07 | P2 | `tests/test_ledger_time_view.py` | AST 门覆盖 `NotEq` 等顺序/等价比较，锁定 supervisor 恢复时刻比较。 |
| F-08 | P2 | `closure.py` | confirm 预采集的 EventTimeError 必须转成结构化 CLI 输入错误，不得裸抛。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖生效前/后、回拨、撤销隔离、首次追加失败与结构化错误。
2. 保留 r6–r11 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-08 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r12.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-17d147231e6a4f17ac88fca5fe78935d.json` 与 `dispatch/DRW-0064/T01/review-result-1.json` 均绑定 D-17d147/run6710，review check 通过。
- 当前 bundle `208316b52f190042c3d57c0c36814b77523b05c55ccedb330b8fed103d00f63b`，24 路径、undeclared=[]、byte diff 228,833 B。
- 行尾归一化记录 `run/r11-newline-normalization.json` 显示 24 路径 AST/文本一致。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
