**暂不受理。** 阻塞项：B 仍可重复验收；C 会静默遗留本地在飞派工；D 的排空已修，但崩溃窗口可漏计本值班派工；E 会把账本已确认的本地 `killed` 恢复成 `completed`。A 的正常正反例通过，但候选过滤仍有两个反例。

**P0**：无。

**P1**

| 项 | 现象与承载行 | 应变红的断言；最小修法 |
|---|---|---|
| B：已验收任务能重新进入评审 | 同一 activation，`accepted → unblocked(reviewing)` 被拒；只插入一条 `blocked`，真实 `_advance` 就对同一 `code:A` 再次请求验收，内存追加端计数 **1→2**。`src/codist/supervisor_judge.py:384` 只检查解封前一帧；`:386` 已无条件接受了这条阻塞；第二次验收来自 `src/codist/supervisor_wake.py:319`。 | 同一 activation 内，两种排列都应断言 `accepted_count("code:A") == 1`。在 resident 折叠中拒绝由 `accepted` 打开的阻塞；不必改 `plan_model`，也不要破坏真正的 `reviewing → blocked → unblocked`。 |
| C：无法处理的在飞项被当作正常等待 | 本地 X `requested → started → 同任务再次 activated → 未决提案`，且 X 的已知信封就绪。分类为 `RETIRED / outside the current task activation`；连续两次公开 `tick` 都返回 `in_flight`，事件增量 0、无暂停。见 `src/codist/supervisor_judge.py:408`、`src/codist/supervisor_wake.py:126`、`:138`。第二种排列不需错配 pin：同目标旧 X 在飞，新 Y 只有 `requested`；`:368` 的 latest 覆盖也让 X 消失于可消费集合。 | 断言**仍在飞但没有可负责的 resident 请求**的本地 worker 产生一次带 X、target 和原因的暂停，而非无限 `in_flight`；不消费错配信封。用完整在飞集合与分类结果对账，不要把所有历史 `RETIRED` 的旧提案重新唤醒。 |
| D：已开始但未扣次的派工可以免费完成 | `src/codist/supervisor_wake.py:184` 启动，`:185` 才持久计费；`dispatch.started` 已在 `:386` 追加。两者间退出后，`:130` 的 `begin_run` 保留旧 duty。内存实测上限 1、两份未计费孤儿：B、A 依次接管并结束，最后仍为 **`dispatches=0, can_dispatch=True`**。 | 断言本值班的首份派工在 `started` 后、扣次前中断并恢复，排空以后**不得再放行下一份新派工**；已扣费孤儿仍不得重复扣次。需要可恢复的值班归属和幂等扣次证据；证据不明时允许既有派工排空，但不能据此放行新派工。不能简单换回 `start_run`。 |
| E：恢复丢失已核证的结束类型 | `src/codist/supervisor_wake.py:237` 先记本地 `ended(killed)`，`:240` 后确认预算 killed。无遗留唤醒包时重放这个窗口，公开 `tick` 返回 `wake/killed`，预算却成了 **`completed/paused`**。`src/codist/supervisor_judge.py:347` 对本地只回答“有 ended”；`src/codist/supervisor_wake.py:122` 因而走通用完成路径。反过来，预算已是 killed、无剩余孤儿时，我也复现了 `killed/draining_to_pause` 连续两 tick 不变。 | 分别断言「账本 killed、预算尚活 → killed」和「已 killed、末份在飞已清 → duty 可排空而不改 run 终态」。恢复判据应返回核证的结束类型；run 终态与 duty 排空分别幂等处理。不要把单纯的 kill **请求**当成 kill 已确认。 |

**P2**

- **A 的成功口径不一致。** `src/codist/supervisor_judge.py:372` 接受 `returned` 且无 `terminal_state` 的旧记录，却不看退出码；`src/codist/submit.py:75` 的成功条件还要求 `exit_code == 0`。我用 V1 形状检查通过的 A=`returned/1`、B=`ready_to_accept/0` 重放，B 被误判为歧义；A 的退出码换为 `None` 也一样。仅在内存加上零退出码条件，两例 B 均可结算，而两个零退出码成功候选仍拒绝。最小修法是对齐成功判据；断言 `B.can_settle is True`。
- **A 的图纸边界没有淘汰旧候选。** 同 pin、无新 `task.activated`，`A 成功结束 → drawing.closed → drawing.reopened → B 成功结束 → completed`，B 被拒；仅去掉边界前 A 的 ended，B 即通过。`src/codist/supervisor_judge.py:366` 记录了边界，`:404` 却只拿它检查最新请求 B，没有在 `:392` 过滤候选 A。最小修法是在取候选时排除请求 seq 不晚于最近关闭／重开的项。此项证明的是历史回放行为，不声称正常关图器一定会产出该前缀。
- **C 的零消费断言依赖请求顺序。** `tests/test_m10_dispatch_wiring.py:677` 断言所有 `_consume` 均未调用。交换两个目标的请求顺序后，仍得到正确的 `propose_pending`，但无信封 A 已被探测一次，B 零次。若合同是“不消费拒绝项 B”，应断言调用 ID 不含 B，并保留两种顺序；若要求“任何消费前先检查全部提案”，则 `src/codist/supervisor_wake.py:124` 需要先扫完信号，两者不是同一保证。

**P3**：无。

**关闭证据表**

| 项 | 判定 | 独立重放／变异结果 |
|---|---|---|
| A 完成归属 | **部分关闭** | 同 activation，A 正常失败、B 成功、一条完成：B 可以结算；A、B 均成功：拒绝歧义。只有 B ended：B 可以结算；只有 A ended 而最新 B 仍在飞：B 不得冒领。删 `judge:418`，双成功歧义变成放行。退出码和重开边界反例见 P2。 |
| B 解封归属 | **部分关闭** | 在已有合法完成归属的前提下，`blocked → unblocked(reviewing)`、前置 `reviewing`、重复两次 `blocked`，均得到 `reviewing` 且可结算；重复阻塞不使解封失效。删 `judge:384` 的源状态检查，连裸 `accepted → unblocked` 也放行；保留原码仍挡不住插入 `blocked` 的排列。 |
| C 生命周期 | **部分关闭** | `ENDED + blocked + 未决提案` 可见；把 `wake:126` 改回只查在飞项，两种请求顺序都从 `propose_pending` 变为 `in_flight`。完全去掉退役过滤，已 accepted 的旧提案又会唤醒。两端过滤有用，但都不能替代“在飞项无人负责”的诊断。 |
| D 排空收口 | **部分关闭** | **已计费** B 持槽、上限 1：B 先结束得到 `B/completed, draining_to_pause, 1`，A 后结束得到 `A/completed, paused, 1`；A 先结束也不提前暂停。只删 `wake:134`，B 先结束时仍 running；继续让 A 结束，A 也仍 running、duty 仍 draining。反向排列中先结束的非所有者 A 不暴露变异，最后结束的 B 才暴露。原 r5 排空缺陷已关，跨崩溃计费未关。 |
| E 持久结束 | **部分关闭** | B 已有普通成功 ended、末帧已 accepted、预算仍 running：无 A 时恢复为 `B/completed`，重复 tick 预算 epoch 不变；有 A 时可在同 tick 结清 B 并接管 A。只删 `wake:122`，后者连续两 tick 卡在 `B/running`。已持久 killed 与 DSH 无信封均未误结清；**只有账本先落 killed** 的反向排列失败。 |

**几个容易混淆的边界**

- **A 的 activation 既看 pin，也看 seq。** `src/codist/supervisor_judge.py:369` 按请求时的 `(pin, target)` 分桶；`:375` 比较任务激活和请求的 **seq**；`:390` 在新任务激活时清候选。不同 target 的早结束不污染 B。同 pin 旧 activation 的 A，若在新激活前结束，删 `:390` 才污染；若在新激活后才结束，去掉 `:375` 的 seq 检查才污染。V1 `task.completed` 加 `dispatch_id` 的实测结果是“出现未登记键”，与 `src/codist/ledger_shapes.py:145`、`:506` 一致；未把显式 ID 当作生产修法。
- **谁能看到 C 的错配？** 运行中重算 `resident_attempts` 的诊断者能看到 `refusal`，人工查账能看到旧 `started`；正常本地 tick 的返回没有原因。收敛守卫在有在飞项时也提前返回，见 `src/codist/supervisor.py:374`。冷启动另有一次对账和 ops 记录，见 `src/codist/supervisor_loop.py:329`、`:352`，不是每 tick 的兜底。相同输入改成 DSH 会走 `wake:138` 的 `remote_unconfirmed`，不能把本地沉默泛化到 DSH。
- **`PENDING` 单独不会制造 `in_flight`。** `src/codist/supervisor_judge.py:413` 将请求单帧判为 pending；`src/codist/supervisor_reconcile.py:288` 要到 `started` 才加入在飞。它查信号，不消费、不结算。实测仅有请求、普通路由仍指向该 active 任务时，到达 `wake:161` 的 `_launch` 探针；有未决提案则唤醒。若同目标另有被它遮住的旧在飞项，才会反复 `in_flight`。此外，本道生产入口在 `wake:389` 才提交执行，**晚于** `started`；不能把所有“进程启动失败”都当作请求单帧。
- **同 tick 的槽位上限不是值班次数上限。** `src/codist/supervisor_wake.py:129`、`:131` 只允许领一个预算槽；第二个不能同 tick 再领槽，但仍可被探测或消费，后续 tick 也可免费接管。正常新派工由 `wake:177` 和 `src/codist/supervisor_budget.py:245`、`:313` 把关；`begin_run` 在 `:320` 保存原 duty。**找不到**恢复路径证明“每个已开始的本值班 dispatch 都付过一次费”的判据。
- **E 的保护是有条件的。** 已持久 killed 不覆盖，靠 `wake:122`、`:100` 的 `is_active` 和 `src/codist/supervisor_budget.py:17` 的活动闭集；`complete_run` 在 `:378` 也拒绝覆盖非活动终态。DSH 要有信封哈希且不是 `channel_deferred` 才确认，见 `judge:347`；无哈希走 `wake:169`，有哈希但 deferred 走 `wake:264`。两种 DSH 排列实测均保留 running 并请求远端确认。

**测试真假**

下列行号均属 `tests/test_m10_dispatch_wiring.py`。其 `harness.tick()` 确实调用公开 `WakeService.tick`，见 `tests/test_supervisor_wake.py:76`；这不等于每个用例的**待测分支**都从 tick 到达。

| 用例 | 实际证明的路径 |
|---|---|
| `:456`、`:560` | 正向 reviewing／accept 走真实 `tick → _tick → _advance`。`:456` 的第二份历史派工是在 `:444` 绕过重派与收敛授权构造的，不证明该派工今天可合法启动。 |
| `:470`、`:500` | 待测拒绝直接调用 `_advance`，分别见 `:482`、`:521`。能杀归属／状态变异，不能证明 `_tick` 会选择该分支。`:486` 更窄，只在 `:497` 调纯折叠；显式 ID 是内存事件。 |
| `:647` | 真 tick、真信号扫描，`publish`、`_consume` 是包装观察，不是替代实现。覆盖 ended／retired，不覆盖全部顺序，见 P2。 |
| `:738` | 真 tick、信封核销及 Budget；A 走真实 `_advance`，B 在 `:726` 的替身里直接追加 accepted。删 `wake:134` 后，首个可见红断言是 `:746`；**不是只影响这一处**，若继续执行，`:756` 的 A 状态和 `:757` 的 duty 也错。 |
| `:765` | `:769` 用真 reconcile plan，但 `:773` 由夹具追加 ended，不是启动整台 supervisor；随后真 tick／Budget，B 验收仍为替身。它能杀 `wake:122`，不能杀 `wake:134`：B 已有 ended，A 又无信封。 |
| `:790`、`:820` | 都走真 tick／Budget。前者验证 DSH 无信封不结清；后者在 `:825` **先调用 `confirm_killed`**，验证的是已持久 killed 不被覆盖。去掉恢复结清接线，单看“不调用 `complete_run`”仍可绿；尤其不能用 `:820` 证明“先有 killed ended、后恢复预算”。 |

**容量与验证边界**

物理行独立复算为 `judge 705/706`、`wake 396/400`、测试 881。为给督导可操作的数字，我在内存编译了一份**仅作容量测算**的改法：A 两处替换净增 0；B 终态保护和 E 分类合计使 `judge` 到 **707/706，差 1 行**；C 未归属在飞诊断和 E 分型恢复使 `wake` 到 **401/400，差 1 行**。这还**不含 D 的持久计费修复**，也不是通过验收的补丁。`drawings/DRW-0054.md:32` 另限 `_tick` 增量，并排除 `supervisor_budget` 写集；建议把 D 的计费所有权单独分图，而不是挤行或取消排空保护。

验证使用 Python 3.12.14、`-B`、一次性**内存事件列表、字典预算存储、字节信封和源码删线重编译**。折叠、公开 tick、所述信封解析与 Budget 转换用生产代码；信封发现、文件锁、暂停投递和追加端用替身。重复验收实验走真实 `_advance`，证据读取与提交端为替身，故结论是**第二次验收请求到达追加端**，不是写出了第二条真实账本。未改文件、未写账本、未跑整套测试；未验证真实 DSH、物理崩溃竞争或完整宿主重启。已裁定排除项未重开。