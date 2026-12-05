**结论：B、A 和原 P2 签名问题关闭；C 只部分关闭。** T02 已经挡不住 T01 收口，但反向解阻仍会重放旧证据。另有两处 r2→r3 的在飞处理回归。以下复现均为只读：未改文件、未写账本、未跑整套测试；涉及写入的复现使用了内存替身。

**P0：无。**

**P1：三项。**

1. **解阻后，同一派工能完成同一任务两次。** `src/codist/supervisor_judge.py:340` 将 `to=current` 折成 `active`，而 `src/codist/supervisor_judge.py:361` 恰好对 `active` 跳过完成记录检查。内存复现：同一派工已产生 `task.completed`，随后 `blocked → unblocked(to=current)`，无新派工；真实 `_advance` 再次返回 `complete`，写口再次收到 `task.completed`（`src/codist/supervisor_wake.py:297`）。题面的字面值 `to=active` 也被放行；它虽能通过 payload 形状检查，却不是合法 `to`，`src/codist/ledger_view.py:85` 会忽略它。**最小修法：**按 FLOW 闭集处理 `to`；回到工作态不能让已用于完成的请求重新取得完成权。补 `current`、`active` 两个反例，断言旧请求不读证据、不跑闸门、不新增完成事件；保留合法 `to=completed` 的待评审路径。
2. **拒绝收口，意外变成了不报告未决信号。** `src/codist/supervisor_wake.py:120` 先 `continue`，使被阻塞的在飞孤儿到不了 `src/codist/supervisor_wake.py:123` 的信号和 stray 检查。内存复现：本地 worker 已 started，同目标有未决 `proposal.raised`，随后任务 blocked；`open_dispatch_signal` 返回 `propose_pending`，真实 `_tick` 却返回 `in_flight`，两项检查调用数均为 **0**。r2 在同一孤儿分支先做这两项检查。**最小修法：**把“是否应唤醒”与“是否可消费回执”分开；拒绝消费不能吞掉未决提案或无主信封。补断言：收到对应唤醒，同时零消费、零任务推进。
3. **两个在飞孤儿会反复占用同一个预算槽，凭空触发熔断。** `src/codist/supervisor_wake.py:125` 在遍历中用 `replace_stale=True` 接管预算；没有信封时继续处理下一个。`src/codist/supervisor_budget.py:308` 只对当前或最后一个派工 ID 去重。以两个合法 target、两个 started、零信封，运行真实 `_tick` 和 `start_run`，仅将预算存储换成内存：第一 tick 登记 `D-02,D-01`，计数 **2**；同一账本再 tick，计数变 **4**。没有新派工。**最小修法：**每轮至多接管一个孤儿，优先保留仍在飞的预算持有者；扫描其他 target 的已结束请求不应改预算。回归断言应同时锁住重复 tick 的计数、持有者，以及 T01 仍可独立收口。

**P2：一项。** `src/codist/supervisor_wake.py:302` 为了同锁登记，复制了 `src/codist/submit.py:675` 的评审请求校验和 payload 组装。现在两边形状相容，但以后只改一处，普通提交与常驻提交就会产生不同合同。**最小修法：**由 `submit` 提供接受已持锁 store、已核历史和显式 `at` 的共用登记函数；保留 wake 的锁内版本复核。不是原签名问题复开。

**P3：无。** 不追加 actor ID 绑定要求。

**关闭证据与红线**

| 项 | 承载行、改坏后的断言 |
|---|---|
| B：读前版本边界 | 去掉 `src/codist/supervisor_judge.py:351` 的 pin 比较，或去掉 `src/codist/supervisor_judge.py:353` 的关闭／重开边界，分别失守“只激活 rev2 图”和“同 rev 重开”。`src/codist/supervisor_wake.py:261` 在证据和闸门之前拒绝；`tests/test_m10_dispatch_wiring.py:248` 至 `:254` 检查拒绝、零证据读取、零闸门、账本不变。 |
| B：锁内边界 | `src/codist/supervisor_wake.py:364` 在锁内比较真实 HEAD，变化时重读；`:366` 对新历史重绑。另做内存复核：tick 快照后只激活 rev2，确实调用一次重读并报 pin 不符。删 `:366`，三种写入的重开断言变红；只绕过 `:301`，评审登记用例变红。变异收据在 `dispatch/DRW-0054/T01/console-r3.log:8568`。 |
| B：事件形状 | **没有往 task payload 加 `revision`。** `src/codist/supervisor_wake.py:322` 把版本写在 `task.completed`、`task.accepted` 的 `object.rev`；`review.requested` 在 `:310` **没有显式 revision**，靠锁内复核与 `dispatch_id` 关联请求。按这三种实际形状构造内存链，`verify_chain` 通过三条；读侧分别见 `src/codist/ledger_view.py:63`、`src/codist/ledger_view.py:99`。 |
| C：已关闭部分 | `src/codist/supervisor_wake.py:119` 若只看第一项，T02 blocked 时 T01 的 `reviewing`／`accept` 断言 `tests/test_m10_dispatch_wiring.py:316` 变红。`src/codist/supervisor_judge.py:333` 若保留旧请求，`:397` 的最新请求身份断言变红。`:340` 若把所有解阻折成 active，`:336` 的 repairing 断言变红。三者均不覆盖 P1-1。 |
| A：统一判据 | `src/codist/supervisor_wake.py:118` 在孤儿／已结束分流前取同一纯投影；`src/codist/supervisor_judge.py:332` 检查合法角色，不比较发起者 ID。跳过 wake 的 `:120`，`tests/test_m10_dispatch_wiring.py:381`、`:382` 分别抓到两条失绑路径错误进入消费／收口。 |
| 原 P2：签名 | `src/codist/supervisor_preview.py:391` 只认同名可关键字参数或 `**kwargs`。恢复为只看参数名，`tests/test_m10_dispatch_wiring.py:417` 的派工成功断言变红；位置专用参数保持默认值的断言在 `:418`。真实 `worker.prepare` 仍声明关键字 `pre_probe`，并在 `src/codist/worker.py:301` 调用。 |

**其余副作用与 K2**

- **清单优先级可接受。** `src/codist/supervisor_wake.py:130` 先收已派结果，`:132` 才读清单；坏清单与合法待收口并存时，**本 tick 收口，不报清单错**。这不是 r3 新增的优先级，也不是派工绕过：清单约束能否**新派**，不撤销已派运行；下一次进入选派仍须先过清单校验，不会探针或启动。已有唤醒包、活动 worker 的 poll 优先级也未变。
- **其余路径没有被删，但不能判整体等价。** 激活前及启动前的 `_breaker_pause` 分别在 `src/codist/supervisor_wake.py:146`、`:169`；无通道的 `channel_deferred` 在 `:173`，DSH 终态处理在 `:255`，剩余在飞 DSH 的 `_remote_pause` 在 `:131`。实际差异是 P1-2 的检查可达性、P1-3 的预算写入次数，不是这些分支消失。
- **折叠与空 pin。** 对截至 seq 1499 的内存快照，41 次单折叠中位数约 **1.0 ms**；不是整 tick 耗时。`src/codist/supervisor_judge.py:322` 每次新建 `DrawingContext`，`record` 只改本次投影，未见外部副作用。`:118` 的空 pin 确实禁止任务收口，符合已关图不得推进；里程碑 `done` **不等于**无活动 pin，有 pin 时仍先收口再分阶段。
- **K2 转绿是真修复，不是 C 的跨任务选择，也不是 preflight 被绕。** r2 经 `src/codist/submit.py:687` 登记评审时没传 `at`，`src/codist/ledger_store.py:232` 因而使用墙钟；r3 在 `src/codist/supervisor_wake.py:310` 改用 tick 时钟。夹具时钟是 **2026-01-02**。只替换同一评审事件的时间，真实 `doctor._future_check` 对 tick 时间通过，对墙钟时间拒绝；第二派仍必经 `src/codist/worker.py:253`。`tests/test_supervisor_wake.py:275` 能证明第二派发生，不能单独证明转绿的原因；最小补强是直接断言评审事件的 `at` 等于登记它的 tick。

暂不受理（阻塞项：P1-1 解阻重放已完成派工；P1-2 被拒孤儿吞掉未决唤醒；P1-3 多孤儿重复计费并误触熔断）