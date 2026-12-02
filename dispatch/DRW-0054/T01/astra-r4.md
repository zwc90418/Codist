**结论：P0 无，P1 有 3 条；暂不受理（阻塞项：同一 activation 的第二份派工仍能重复完成、已退役派工能反复唤醒、终态预算槽阻止孤儿接管）。**

**P0**：无。

**P1**

1. **F1 只防住了第一次完成，没有防住同一 activation 内更晚的完成。** `src/codist/supervisor_judge.py:351` 用 `setdefault` 留下**首次**完成序号，`:364` 却拿它判断“这份请求之后是否完成过”。内存反例：A 请求于 seq 4、完成于 7；解封到 `current` 后，独立请求 B 于 10、完成于 13。此时 B 被 `:368` 错拒评审；再一次 `blocked → current`，B 反而没有 refusal。真实 `_advance` 对 B 返回 `complete`，内存追加端又收到一条 `task.completed`。**应红断言：**B 已完成后再次解封，新增完成、证据读取均为 0；当前不满足。**最小修法：**按 activation 保留足以判断“该请求之后有无完成”的完成序号，不用首次完成代替；同时保留“晚于完成才出现的请求不得冒领那次评审”的反例。这是 r4 新拒绝条件的漏判，不涉及 actor。
2. **F2 把“被拒孤儿仍应报信号”扩大成了“所有历史拒绝项都能叫停当前图”。** `src/codist/supervisor_wake.py:122` 的条件是 `attempt.refusal or did in in_flight`；有 refusal 就不要求仍在飞。`src/codist/supervisor_judge.py:413` 只按图号、任务号和未决 ID 匹配提案，不区分 revision 或 activation。内存反例：rev1/T01 已结束且已接受，其后出现 T01 提案；rev2/T02 正在飞且尚无信封。真实 `_tick` 返回的是 **rev1/T01 的 `propose_pending`**；只清唤醒包仍会重发，补 `proposal.decided` 才恢复 `in_flight`。**应红断言：**退役 T01 的信号不应暂停 rev2/T02；同时，尚在飞但 blocked 的 T01 仍应唤醒且 `_consume == 0`。**最小修法：**把拒绝项的信号检查限定到仍在飞或能绑定当前生命周期的派工；无主信封保持独立检查，不要恢复成“先跳过所有 refusal”。
3. **F3 把“存在预算记录”误当成“预算槽仍被占用”。** `src/codist/supervisor_wake.py:119` 只判 `active is not None`；`src/codist/supervisor_budget.py:379` 完成后保留记录，状态是 `completed`，不会变回 `None`。内存预算使用真实 `start_run`、`complete_run`：B 持槽，B 完成后 A 仍在飞且无信封；连续两个真实 `_tick` 均返回 `in_flight`，所有者仍为 `B/completed`，计数仍为 1。只要没有外部事件，这一状态就不会自行改变：`:125` 不接管，`:133` 在选择器之前返回，本地孤儿也不走 `src/codist/supervisor_wake.py:216` 的活动进程预算检查。**这是必须补的修复，不是可接受的等待。** **应红断言：**B 先结束时，下一 tick 对 A 接管一次；再一 tick 不重复计费。**最小修法：**保护仍在飞的活所有者，不把 `completed`／`killed` 记录当占槽；无信封的本地孤儿还须有可达的有界复核或唤醒出口。不能反过来仅凭超时宣告远端已终止。

**P2**

1. **同一条 `task.unblocked` 仍有两种业务解释。** 内存中把同一事件序列交给四个真实折叠器：`to=current` 时，judge/plan 得 `active`，view/converge 得 `current`，只是名称不同；非法 `to=active` 时，judge/view/converge 均保持 `blocked`，**只有 plan 变成 `active`**。合法的 `repairing/completed/reviewing/pending` 也全部被 plan 读成 `active`。承载点是 `src/codist/plan_model.py:22`、`src/codist/plan_model.py:236`；另外三处检查在 `src/codist/supervisor_judge.py:344`、`src/codist/ledger_view.py:85`、`src/codist/supervisor_converge.py:193`。这不是纯显示差异：`src/codist/supervisor_adhoc.py:212` 优先选取 plan 判为 `active` 的任务。**应红断言：**非法值之后四方归一化状态均为 `blocked`；修到 `repairing` 后不得被预览选作普通活动任务。**最小修法：**让 `plan_model.task_state` 同样按 FLOW 检查 `to`，只将合法 `current` 映射为 `active`。这是既有读侧缺口，不归为 r4 新增 P1；若超出写集，应单独授权。
2. **非所有者收口会提前宣告熔断排空。** `src/codist/supervisor_wake.py:99` 只为匹配的所有者调用 `complete_run`，但 `:100` 对任意 `did` 都调用 `on_inflight_settled`。内存实测：上限取 1，B 持槽并处于 `draining_to_pause`；只执行 `_finish_budget(A)`，结果是 **B 仍 `running`，duty 已 `paused`，简报 `in_flight_draining=False`**。状态写入在 `src/codist/supervisor_budget.py:391`。**应红断言：**A 先收口不能把仍在飞的 B 报为已排空。**最小修法：**依据剩余在飞事实决定是否结束 draining，而不是把任一 `_consume` 成功当成全局排空。r4 的双孤儿用例在 `tests/test_m10_dispatch_wiring.py:529` 将上限设为 3，未触及此分支。

**P3**：无新增项。不追索 actor ID。

**关闭证据表**

下表是我在内存中替换单个分支后观察到的结果，不是转述 worker 的测试退出码。使用真实 `_tick`、`_advance`、折叠器及预算状态机；文件、锁、证据和追加端按各探针需要替换。

| r3 项 | 判定 | 抽查变异与红断言 |
|---|---|---|
| P1／F1 重复完成 | **部分关闭** | 单请求序列禁用 judge `:364`，真实 `_advance` 多发一次 `task.completed`；只禁用 wake `:153`，`_launch` 从 0 到 1；只禁用 judge `:344`，非法 `active` 从 `blocked` 变 `active`。分别对应 `tests/test_m10_dispatch_wiring.py:446`、`:450`、`:458`。双请求反例仍失败。 |
| P1／F2 被拒孤儿吞信号 | **部分关闭** | 让被拒项跳过 wake `:122`，blocked 孤儿的未决提案从 `propose_pending` 变 `in_flight`；去掉 `:123`，无信号对照进入 `_consume` 一次，随后才被内层绑定拒绝。对应 `tests/test_m10_dispatch_wiring.py:498`、`:505`。原漏报修实，但新增历史误报。 |
| P1／F3 多孤儿重复计费 | **部分关闭** | 原版两 tick 计数 `1 → 1`；忽略 wake `:119`，第二 tick 多一次 `start_run`；禁用 `:127`，首 tick 第二次接管触发预算冲突。对应 `tests/test_m10_dispatch_wiring.py:547`、`:549`。稳定持槽成立，终态换手不成立。 |
| P2／F4 重复登记，含 K2 时钟 | **关闭** | 两入口共用登记时，内存追加端均观察到持锁、`locked=True`、时间 `2026-01-02T00:00:03+00:00`。去掉 wake `:305`，调用数 `2 → 1`；只换为不同的墙钟，调用仍是 2，但实际登记时间不再等于 tick。分别打破 `tests/test_m10_dispatch_wiring.py:576`、`:578`。 |

**其余必答边界**

- **选择器与 repair：**`src/codist/supervisor_wake.py:151` 重新按**所选 target** 取 attempt；`:153` 只挡该 target 且 refusal 恰为 `COMPLETED_REOPEN`，不是一项拒绝就封锁所有 target。`to=repairing` 不命中它；`:155` 走原有 `repair` 指导唤醒，**不是** resident 自动 `_launch`。能跨 target 抢先暂停的是 `:122`，不是 `:153`。
- **“第二 tick 不重发”与“恢复后不再卡”不是同一性质。** 实码有题中六类旧理由，加 F1 新理由，共 **7 个出口**：pin 不符 `judge:356`、关图/重开 `:358`、无 run ID `:360`、activation 不符 `:362`、已完成又回工作态 `:364`、状态不可结算 `:366`、请求不早于完成 `:368`。我逐个构造后均得到：**有未决提案时唤醒 → 留包时 `paused` → 只清包又唤醒**。`src/codist/supervisor_wake.py:113` 是留包短路，`:89` 在无活动进程时还会请求停机，所以不是常驻进程自行刷包；问题是恢复后重建同一暂停。`:161` 的 `_stray` 以全局已知 `run_id` 判定：上一轮**已知**信封不算 stray，真正陌生的遗留信封会以当前扫描 target 名义抢先暂停，并不能证明信封属于该 target。
- **F4 锁与快照：**普通程序入口 `src/codist/submit.py:687` 与 wake `src/codist/supervisor_wake.py:303` 对同一 root 使用同一账本锁文件，路径定义在 `src/codist/ledger_store.py:89`。普通入口锁内读历史，显式 `at` 优先，仅缺省取墙钟；wake 先在 `:304` 复核、后在 `:305` 登记。HEAD 变化时 `src/codist/supervisor_wake.py:359` 重读，`src/codist/submit.py:668` 优先用返回的 `current`，**没有退回旧快照**。能定位到普通 Python 入口 `begin_code_review`；独立 CLI 命令到该函数的接线**找不到**，不把函数测试称为 CLI 端到端验证。
- **五处测试的真假路径：**`tests/test_m10_dispatch_wiring.py:436` 走真 tick，证据、读和 gate 是 `wraps`，`_launch` 是哨兵；所以删 `:153` 后，“无新增 `dispatch.requested`”本身仍会绿，真正抓错的是 `:450`。`:453` 的准备经过真 tick，但非法事件后的断言只调用真实 judge，不覆盖其他投影。`:474` 替换执行线程和 probe，不替换 `_tick` 或 refusal；第二 tick 测的是留包短路。`:509` 用真 tick 和真 Budget，只把预算持久层放在内存里，但只测**非所有者先结束**。`:556` 的 wake 走真 `_advance`，手工侧截获 append；我删除登记调用后，`:575` 的 `action == reviewing` 仍成立，真正有效的是登记次数、实际事件及精确时间断言。
- **单动作、规模与成本：**`src/codist/supervisor_wake.py:126` 接管后，同 tick 可以在 `:128` 消费、`:129` 结算；不是“只有一次写操作”。但 `:131` 结算即返回，未结算且仍在飞则 `:133` 返回，不会再落到 `:156` 派工。wake 实数 **390 行**，相对 `dispatch/DRW-0054/T01/prompt-r4.md:75` 的 395 行净减 **5**，两项行数门禁均满足。只读验证所得快照为 **1500 条、39 个 target**；17 次单独 `resident_attempts` 中位数约 **1.0 ms**。`src/codist/supervisor_judge.py:327` 全量扫描，`:353` 还排序；拒绝项又可能各自扫描历史。没有固定耗时上界，也没有证据把这次单折叠数字判作整 tick 不可接受。

**未验证：**未改文件、未写账本、未跑整套测试；未实启 worker/DSH，未测跨进程锁竞争、整 tick 性能或大账本压力。ARCH ratchet 与点名的两条既有 K2 失败均未重跑、不计为 r4 缺陷；上述阻塞项来自独立内存反例，不依赖豁免项。