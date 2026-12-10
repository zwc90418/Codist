# DRW-0064/T01 rev3 r21：官方 HostReview 剩余 7 项修复

## 结论

官方 HostReview 报告 `reviews/D-ed29804bf44247d98f73145ca9d423f8.json`，SHA-256 `2ee9128cfe3a1e1a73b27d0da6621f3a4b80ae41151fd6d660e0b02132fa4eca`，receipt completed，review check 通过。结论 **fail**：P1=3、P2=3、P3=1。

批准一次有界修复续派，逐条修复 F-01–F-07 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `closure.py` | 同一 AC 的人工记录必须绑定同一条状态/时间/证据；重复 AC 直接阻断，不得拼接首条状态与末条时间。 |
| F-02 | P1 | `supervisor_wake.py` | 常驻第二次 tick 不得把物理账本中已存在但不可见的 ended 判为漂移；按冷启动同样规则幂等延后。 |
| F-03 | P1 | `supervisor_wake.py` / `submit.py` | review.requested 查重必须覆盖完整物理历史，避免历史倒序时重复追加同一 review_id。 |
| F-04 | P2 | `supervisor_wake.py` | conclusion=pass 但 P1 豁免到期时，先锁内分类并返回 repair，再决定是否运行注册门禁。 |
| F-05 | P2 | AST 门 | 覆盖普通时间序列下标 `stamps[0] > cutoff`，补正反例。 |
| F-06 | P2 | `closure.py` | closure check 与 confirm 对人工 AC 使用同一精确时刻口径，不得检查通过而确认失败。 |
| F-07 | P3 | `activation.py` / `supervisor_adhoc.py` | 将 adhoc 文件指纹交接函数迁到 adhoc/恢复职责模块，activation 只保留图纸激活逻辑。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖重复人工记录、隐藏 ended、隐藏 review 请求、到期 P1 门禁顺序、AST 下标、check/confirm 一致性与职责归属。
2. 保留 r6–r20 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-07 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r21.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-ed29804bf44247d98f73145ca9d423f8.json` 与 receipt completed，review check 通过。
- 当前 bundle `a25bfedd778aa7ff0637a395a9d40439eb71f7da0300261f2f020c423cfc11d3`，24 路径、undeclared=[]、byte diff 531,271 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
