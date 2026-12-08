# DRW-0064/T01 rev3 r15：官方 HostReview 剩余 6 项修复

## 结论

官方 HostReview 报告 `reviews/D-7fca4f9482324c2cac5700cd618c4b75.json`，SHA-256 `05f1c46bcd27fa550118eb91774e70856195f75e1c39115519837e8de90c8881`，receipt completed，review check 通过。结论 **fail**：P1=4、P2=2。

批准一次有界修复续派，逐条修复 F-01–F-06 并补回归；修复后重建 bundle 并再次运行官方 HostReview。本裁决不是受理。

| ID | 级别 | 位置 | 必须修复 |
|---|---|---|---|
| F-01 | P1 | `supervisor_wake.py` / `worker_receipt.py` | worker 收据的结束时刻/耗时必须与真实 ended 事件一致；消费延迟、时区表示差异不得导致 E_RECEIPT_TIME_MISMATCH。 |
| F-02 | P1 | `supervisor_preview.py` | 自定义派工关图复核使用锁内有效时刻，不得锁前旧前缀放行后锁内追加。 |
| F-03 | P1 | `supervisor_wake.py` | 常驻督导在时钟回拨到 requested 之前时，不得把已有完成信封的轮次判为无效；按锁内有效时刻恢复绑定。 |
| F-04 | P1 | `supervisor_adhoc.py` | 临时写任务在锁内取得有效时刻后，按该时刻复核主任务在途与预算，禁止双写者。 |
| F-05 | P2 | AST 门 | 覆盖 `for row, effective in prefix_effective_times(...)` 解包后的时间比较，补反例。 |
| F-06 | P2 | `supervisor_wake.py` | 账本轮转后当前段为空时，首次 requested 失败要正确判断未持久化并清理准备物，同 run 可重试。 |

## 执行要求

1. 每条 finding 补真实回归测试，覆盖消费延迟、Z/+00:00、回拨、关图、双写者、AST 解包与轮转后失败重试。
2. 保留 r6–r14 全部契约、行尾风格、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-06 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r15.md`；不得请求宿主评审，由督导重建 bundle 后运行官方 HostReview。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告。

## 证据

- 官方报告 `reviews/D-7fca4f9482324c2cac5700cd618c4b75.json` 与 receipt completed，review check 通过。
- 当前 bundle `79546a3d5ddd91c8015bbe851448f6ae044cf26828a6eb15cf7f723ae3052e2a`，24 路径、undeclared=[]、byte diff 341,624 B。
- 行尾归一化已保持，后续不得重新引入 CRLF/LF 噪声。

## 后续

修复后仍须官方 HostReview 与督导复跑；P0/P1 未清零不得受理或开 T02。T01 accepted 后先恢复原生 worker 配置并完成逐任务 GitHub 同步。
