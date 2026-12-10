# DRW-0064/T01 rev3 r11：验收评审 7 项修复与行尾归一化

## 结论

正式 astra 验收报告 `reviews/D-efd14a9758d64066b3e33f19e8597ee8.json`，SHA-256 `190ab34b07cf729048a00ec4c952fe5840965dff5a723a2d88edc6d6276f8983`，官方 review check 通过，结论 **fail**：P1=6、P2=1。

批准一次有界修复续派，修复 F-01–F-07，并将 24 个代码/测试路径的行尾归一化到 pre-r6 基线风格，消除 1.2MB byte diff 中的纯行尾噪声。归一化后督导重建 bundle 并运行官方 HostReview，不再使用归一化评审管线。本裁决不是受理。

## 必须修复

| ID | 级别 | 位置 | 要求 |
|---|---|---|---|
| F-01 | P1 | `supervisor_adhoc.py` | 探测期间墙钟回拨不得拒绝合法启动；requested/started 使用同一请求/锁内有效时刻。 |
| F-02 | P1 | `closure.py` | 收口 confirm 的采集日与提交日共用账本有效日期，墙钟跨日回拨不得误报 HEAD 漂移。 |
| F-03 | P1 | `supervisor.py` | 新裁决不得在锁外调用注入写者时钟；锁外仅可用独立墙钟做租约预检，锁内 gate_time 恰读一次。 |
| F-04 | P1 | `tests/test_ledger_time_view.py` | AST 门必须覆盖 `max/min` 等调用中对事件 at 与观察时刻的比较，并补反例。 |
| F-05 | P1 | `supervisor_authority.py` | PRD grant 撤销必须识别十进制 grant_id，复用 ledger_core.revocation_refs 或等价闭集。 |
| F-06 | P1 | `supervisor_loop.py` | 冷启动遇有效但尚未到观察时刻的完成收据应延后，不得抛 E_TYPE_MISMATCH；与常驻入口一致。 |
| F-07 | P2 | `supervisor_wake.py` | 工作树基线采集与 managed dispatch 登记移到账本写锁外；锁内只做 HEAD/门禁复核与事件追加。 |

## 行尾归一化

- 对当前 24 个代码/测试路径，读取 D-214 持久化 pre-r6 基线字节；基线为 CRLF 的文件恢复 CRLF，基线为 LF 或新增文件使用 LF。
- 只允许换行字节变化；归一化前后 `ast.dump` 与去行尾文本必须完全一致。
- 保存逐文件前后 SHA-256、行尾风格与 AST 一致性证据。
- 不得借归一化修改语义、删断言或调整写集。

## 执行要求

1. 每条 finding 补真实回归测试；F-07 须证明基线准备期间另一写者可追加，锁内不再扫描工作树。
2. 保留 r6–r10 全部契约、journal 恢复、公开错误面与 90 项 C-06。
3. 已封顶文件净增 ≤0；`ledger_store.py` ≤423；新模块 ≤400；单函数 ≤150。不得删 case、skip/expectedFailure、留 force 后门。
4. 复跑 C-01–C-08、F-01–F-07 定向测试与相关兼容测试，保存真实输出。
5. 写 `dispatch/DRW-0064/T01/repair-r11.md` 与 `run/r11-newline-normalization.json`。
6. 不写 Git、不手改账本/注册表/图纸机器块/正式评审报告；不请求宿主评审。

## 证据

- 验收报告 `reviews/D-efd14a9758d64066b3e33f19e8597ee8.json` 已通过官方 review check。
- 当前 bundle `29b9c867…6350`，24 路径、undeclared=[]；byte diff 1,209,770 B，归一化语义 diff 200,858 B。
- pre-r6 基线由 D-214 的 HostBundleState 持久化，可逐文件读取。

## 后续

修复后督导重建 bundle，目标 byte diff < 1MiB；运行官方 HostReview 取得真实 completed 回执后再受理。P0/P1 未清零不得受理或开 T02。
