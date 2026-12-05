**暂不受理。** 阻塞项：F1′ 仍可冒领完成、重复验收；F2′ 会漏报已 ended 但未结算的阻塞提案；F3′ / P2-2 在所有者先结束或从已有 ended 恢复时，仍可能让另一份在飞派工无法收口。

**P0**：无。

**P1**

| 项 | 实测现象与承载行 | 应红断言；最小修法 |
|---|---|---|
| F1′：请求早于完成，不等于这次完成属于它 | 同一 activation 先完成 A、B，再排列 **C 请求 16 → 任务完成 17 → C 启动 18 → C 结束**。真实 `_bound_attempt` 返回 `refusal=None`；C 在完成发生时甚至尚未启动。`src/codist/supervisor_judge.py:351` 只记任务的最新完成序，`src/codist/supervisor_judge.py:368` 只比请求序；`task.completed` 的契约没有派工 ID，见 `src/codist/ledger_shapes.py:145`。 | 应断言 C 在读证据之前被拒，不能登记 `code:C`。对本路径以同一派工成功 ended 在完成之前为必要条件；有多个候选时须有唯一归属证据，否则拒绝，不能只取最后一个请求。 |
| F1′：没有阻塞，也能靠一条解封重新验收 | `repairing`、`skipped`、`skipped→resumed`、`accepted` 后直接来 `unblocked{to=reviewing}`，四组真实折叠均从拒绝变为 `reviewing / refusal=None`。最后一组跑真实 `_advance`，内存追加端收到同一个 `review_id` 的**第二条** `task.accepted`。`src/codist/supervisor_judge.py:344` 检查的是“假如源状态是 blocked，目的是否合法”，没检查实际源状态；验收落点是 `src/codist/supervisor_wake.py:316`。 | 应断言无匹配阻塞的解封不改变状态，已接受的 `code:A` 始终只有一条验收。先核对本 activation 确有未解除的阻塞，再应用 `to`；保留真正从 reviewing 暂停再恢复的路径。不需要改已排除的 `plan_model`。 |
| F2′：未决提案被 ended 提前消音 | 同一图同一 activation，B 已 `dispatch.ended`、任务 `blocked`、提案未决，A 仍在飞。真实 `_tick` 返回 A 的 `in_flight`，没报 B 的 `propose_pending`。`src/codist/supervisor_reconcile.py:293` 在 ended 就移出在飞集；`src/codist/supervisor_wake.py:124` 因此不查信号，`src/codist/supervisor_wake.py:126` 又让 refusal 跳过 `_settle`。**不是所有 ended 都漏**：可绑定者还会在 `src/codist/supervisor_wake.py:168` 查信号。 | 应断言未结算、仍属本 activation 的 blocked B 唤醒一次，且不消费；把 B 换为已 accepted 的退役项则不唤醒。把“当前生命周期尚待处置”与“进程在飞”分开判，不要恢复宽泛的 `refusal or in_flight`。 |
| F3′ / P2-2：所有者先结束，排空反而阻止消费 | 上限 1，B 持槽，A 已在飞。B 先结束后，正确留下 `B/completed + draining_to_pause`。即使 A 的信封已就绪，下一次公开 `tick` 也返回 `E_SUPERVISOR_WAKE_INVALID`，**A 的 `_consume` 调用数为 0**。`src/codist/supervisor_wake.py:129` 在消费之前把接管当作新派工计费，`src/codist/supervisor_budget.py:245` 拒绝非 running 的 duty。 | 应断言 B 先收口后 A 仍可消费，累计计费保持 1，最后才变 `paused`。排空期间禁止**新派工**，但不要让新派工的收费门禁挡住**既有派工**的信封消费。 |
| F3′：已有 ended 的所有者不一定释放预算 | 模拟 B 的 ended 已存在、预算仍为 `B/running`，A 无信封。真实 `_settle` 进入终态分支；把 B 推至 accepted 后，连续两次真实 `_tick` 均返回 `in_flight`，预算仍为 `B/running`、计数 1。`src/codist/supervisor_wake.py:135` 走 `_settle`，`src/codist/supervisor_wake.py:168` 直达 `_terminal`，没有 `_finish_budget`。启动对账本来就能先写 ended，见 `src/codist/supervisor_loop.py:348`；这不是必须靠伪造预算才会出现的先后序。 | 应断言从持久 ended 恢复也能幂等结清匹配的预算所有者，下一 tick 由 A 接管一次。以已验证的派工终态对齐预算，不能只在本进程亲自 `_consume` 成功时释放；保留 killed 与远端未确认的区别。 |

**P2**

- **无主信封的全局暂停合理，但归因错误。** A 在飞、较新的 B 已 accepted，放入不匹配任何请求的 `mystery.done.json`，真实 `_stray` 的暂停目标是 **B/T02**。`src/codist/supervisor_wake.py:125` 把当前遍历目标传给全局扫描，`src/codist/supervisor_wake.py:164` 原样写进包。应断言交换 A/B 请求顺序不改变告警归属。最小修法：保留全局暂停，用空目标或 inbox 作为主体，保留信封路径，不指向碰巧先遍历的任务。
- **排空测试不能证明生产接线存在。** 在内存中删除 `src/codist/supervisor_wake.py:132` 的 `_finish_budget(did, at)`，使用内存夹具执行 `tests/test_m10_dispatch_wiring.py:654` 的**原断言体，仍全部通过**。原因是 A 非所有者，漏调在此排列无可见效果；B 的最后结清又由 `tests/test_m10_dispatch_wiring.py:666` 手调。应补“所有者先结束”和“ended 已存在”两例，最后状态只能靠 `tick` 到达，不能由测试调用 `_finish_budget`。

**P3**：无。

**关闭证据表**

| 项 | 判定 | 独立变异与对照 |
|---|---|---|
| F1′ | **部分关闭** | A/B/C 三份请求各自完成再解封，现实现三次都拒绝重复完成；换回 `setdefault` 后，B、C 均错拒评审、又放过重开。合法的单请求单完成实际得到 `reviewing→accept`；在两步间插入真实的 `blocked→unblocked{to=reviewing}` 也得到 `accept`。新 `task.activated` **不会复活上一轮完成**：旧请求被 activation 序拒绝，新请求没有本轮完成也被拒，见 `src/codist/supervisor_judge.py:349`、`src/codist/supervisor_judge.py:362`。未关的是完成归属和无前态解封。 |
| F2′ | **部分关闭** | 对照只把 B 从 blocked 换成 accepted，现实现两者都不报；把信号条件变回 `refusal or in_flight`，两者又都报。两种实现各错一边，证明缺的是“当前但未结算”这一类，不是少加一个 `or`。 |
| F3′ | **部分关闭** | 正常 running duty 下，B 完成后两 tick 都保持 `A/running`、累计 2；改回“预算记录非空即占槽”，两 tick 都停在 `B/completed`、累计 1。删除 `src/codist/supervisor_wake.py:130` 后，双孤儿同 tick 第二次认领导致预算冲突，**不是**成功占了两槽。尚未覆盖恢复时预算仍 running、以及 duty 正在排空的排列。 |
| P2-2 | **部分关闭** | A 非所有者先结束，现实现保持 `draining_to_pause`，B 最后结束才 `paused`；删除 `src/codist/supervisor_wake.py:101` 的在飞检查，A 一结束就提前 `paused`。反向排列 B 先结束则卡在 A 消费前：**不提前排空已证，最终能排空未证且有反例**。 |

**占槽、竞争与锁序**

- `RunBudgetState.is_active` 只含 `running`、`wake_pending`、`awaiting_intervention`；`completed`、`killed`、`reclaimed_unreachable` 不占槽。`draining_to_pause` 是 **duty** 状态，不是 run 状态，可以同时有或没有活的所有者。定义见 `src/codist/supervisor_budget.py:17`、`src/codist/supervisor_budget.py:134`。
- **没找到同一 tick 的 `:121` 与 `_finish_budget` 并发写。** 主循环同步调用 tick（`src/codist/supervisor_loop.py:396`），孤儿消费后结清并返回（`src/codist/supervisor_wake.py:132`）。预算 `read` 只是快照；外部变更可令它变旧，但 `start_run` 在预算锁内重读并检查所有者（`src/codist/supervisor_budget.py:306`、`src/codist/supervisor_budget.py:312`）。这能防双占，不能修复上述错误拒绝，也不代表快照和账本构成原子事务。
- **没找到题述 AB-BA 锁序。** 消费路径是 `_consume → _append_at_head` **取账本锁、追加、释放**（`src/codist/supervisor_wake.py:258`、`src/codist/supervisor_wake.py:323`），然后 `_finish_budget → complete_run` **取预算锁、释放**。排空路径是 `complete_run` 已返回 → `verified_events` **无账本写锁地扫描校验**（`src/codist/ratchet_inputs.py:151`）→ `on_inflight_settled` **再取预算锁**（`src/codist/supervisor_budget.py:387`）。反过来，已有 ended 的 `_settle → _advance` 可取账本锁，但该路径**没有调用 `_finish_budget`**；这里的问题是漏结清，不是死锁。账本读取与后续预算写之间仍有快照窗口，未做跨进程竞态实验。

**八处测试的真实边界**

以下行号均指 `tests/test_m10_dispatch_wiring.py`。八处都使用真实 `tick → _tick`；差别在于目标分支是否真的走到，以及是谁把状态送到那里。

| 入口 | 真实经过 | 替身或绕过 |
|---|---|---|
| `:456` | B 的 `_settle → _advance → reviewing → accept`；建史也走真实完成路径 | `:443` 用假通道，并绕过重派裁决与派工守卫来构造历史 B；不证明今天能合法派出 B。 |
| `:469` | 真实拒绝分支；建史走 `_advance` | 被拒的那一 tick **不应**进入 `_advance`。证据、读取和门禁都是 `wraps` 计数；`_launch` 是固定返回替身。 |
| `:510` | 真实信号检查、预算启动与暂停；`_consume` 是真实方法的 spy，断言零调用 | 待决 `Future` 与通道探测为替身，没有 worker 终态、`_advance` 或 `complete_run`。 |
| `:559` | 历史 T01 真正完成、评审、验收；新 tick 真查 T02 信号并走预算接管 | T02 的 requested/started 是夹具追加，不是第二个 worker 真启动；信号方法是 `wraps`。 |
| `:611` | 真实预算接管、重复 tick 和非所有者 A 的 `_advance` 三步 | `:601` 替换预算底层读写，不替换预算状态机；B 未结束，不证明所有者 `complete_run`。 |
| `:630` | 真 `complete_run`，再经真实 tick 接管 A 两次不重复收费 | 所有者 B 的 `complete_run` 由测试在 `:642` 直接调用，不是 `_settle` 或 `_finish_budget` 触发。 |
| `:633` | 真 `confirm_killed`，再经真实 tick 接管 A | `:644` 直接确认 killed；不走生产 kill 路径，也不测 `complete_run`。 |
| `:654` | A 的非所有者消费与 `_advance`；末段真实预算转换和 `complete_run` | B 的 ended 由夹具追加，最后手调 `_finish_budget`。删生产接线仍绿，见 P2。 |

**验证范围。** 使用 Python 3.12.9、`-B`、一次性内存事件列表、字典预算存储和内存源码变异。折叠、`_tick`、所述 `_advance` 分支及预算转换用生产代码；证据/提交 I/O、信封到达、暂停投递、物理锁和追加端按探针替换。因此重复验收指**追加端收到了两次验收请求**，不是声称写出了两条真实账本记录。未改文件、未写账本、未跑整套测试；未验证真实 DSH、物理锁竞争和全宿主恢复。ARCH、两条既有 K2、P2-1 及 actor 裁定均未重开。