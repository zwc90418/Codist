# DRW-0064/T01 rev3 r16：官方 HostReview 剩余 5 项修复

## 结论

官方 HostReview 报告 `reviews/D-559138bde6304c938b821546d806b8eb.json`，SHA-256 `f41e0e23a485b2d483b341d88ea178559e70e0d9e91c481ba54cfa6e01936021`，receipt completed，review check 通过。结论 **fail**：P1=4、P2=1。

批准一次有界修复续派，逐条修复 F-01–F-05 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `closure.py` | confirm 不得仅凭锁外读数拒绝；债务/豁免/收口判定在锁内有效时刻完成，锁外采集只作预备。 |
| F-02 | P1 | `supervisor_adhoc.py` | 探针返回后按锁内有效时刻复核 current_task、活动 pin 与写集，任务切换时拒绝旧写集。 |
| F-03 | P1 | `supervisor_adhoc.py` | started 已落盘但 HEAD 失败时保留 inflight/基线/状态，不得恢复 drained 并删除恢复材料。 |
| F-04 | P1 | `supervisor_authority.py` | 撤销生效必须复用授权查询的时间顺序规则；早于 grant.recorded 的历史撤销不得移除授权。 |
| F-05 | P2 | AST 门 | 追踪 `timed = visible_prefix_times(...)` 局部变量再到 For 解包的比较，补反例。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖锁外回拨、探针期间任务切换、HEAD 失败、历史倒序撤销与 AST 局部变量。
2. 保留 r6–r15 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-05 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r16.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-559138bde6304c938b821546d806b8eb.json` 与 receipt completed，review check 通过。
- 当前 bundle `17c56def27f8470a76f694f0bff3897ac94d95c0b41bf5d59f04795c902d0f09`，24 路径、undeclared=[]、byte diff 367,157 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
