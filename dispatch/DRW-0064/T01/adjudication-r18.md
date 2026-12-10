# DRW-0064/T01 rev3 r18：官方 HostReview 剩余 6 项修复

## 结论

官方 HostReview 报告 `reviews/D-d213ef86790f4c76a84a739194888f22.json`，SHA-256 `42ad50c9e91a8845d37cf44b9b99ac37c88c7aff159afd61d64862d0a3889c6e`，receipt completed，review check 通过。结论 **fail**：P1=5、P2=1。

批准一次有界修复续派，逐条修复 F-01–F-06 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `ledger_core.py` / `supervisor_authority.py` / 测试 | 撤销先后按前缀有效时间判断，不按原始 at；定向撤销在有效时刻已可见即生效。迁移 r16 的错误期望并保留同刻/歧义反例。 |
| F-02 | P1 | `supervisor_wake.py` | 常驻发布终态唤醒前，必须在 ended 的可见前缀内重读请求与终态；不可见则延后。 |
| F-03 | P1 | `supervisor_adhoc.py` | adhoc 当前任务/权限检查移到锁内有效时刻，墙钟早于激活不得误拒。 |
| F-04 | P1 | `closure.py` | hold/阻断检查必须始终先于证据命令执行，地基激活不得绕过。 |
| F-05 | P1 | `supervisor_adhoc.py` | 所有者移交失败不得留下已 STARTED、未运行且不可恢复的轮次；先移交再 STARTED，或保留可重试状态。 |
| F-06 | P2 | AST 门 | 覆盖 `timed[0][1] > cutoff` 等二元组下标读取，补反例。 |

## 执行要求

1. 每条 finding 补真实回归测试；F-01 明确按 AC-236 前缀有效时间迁移旧原始 at 期望，不得削弱撤销/歧义安全断言。
2. 保留 r6–r17 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-06 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r18.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-d213ef86790f4c76a84a739194888f22.json` 与 receipt completed，review check 通过。
- 当前 bundle `3f6e7a3673cbd453634f2df1ad20c5b0541beac0a8285af6ff7e0f43aee4a783`，24 路径、undeclared=[]、byte diff 465,971 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
