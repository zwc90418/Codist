**暂不受理：两条 P1。B 在同一 activation 内仍可对 `code:X` 验收两次；C 在另一个本地 worker 仍活跃时会跳过无人负责的在飞项。** E 和 A 的零退出码判据关闭；四处腾行合并均语义等价。两条 P1 都已验证有净增 **0 行**的修法，不需要改 `supervisor_budget`，也不需要因容量另开图。

**分档发现**
- **P0：无。**
- **P1／B：验收终态仍可被中间事件洗掉。** `src/codist/supervisor_judge.py:384` 只拦终态直接进入 `blocked`。同一 activation、同一 X，已有 `task.accepted(code:X)` 后追加 `task.repairing → task.blocked → task.unblocked(to=reviewing)`，公开 `tick` 经真实 `_advance`、追加前复检，返回 `accept`；内存账本中 `accepted_count("code:X")` 从 **1 变 2**。`accepted → repairing` 不是合法业务转移，但 `task.repairing` 的角色及形状校验不拒绝它，不能靠追加端兜底。最小修法：已 `accepted` 的任务，除新 `task.activated` 外，不再让后续任务事件改写其 resident 状态。内存改写后，同一反例不再验收，计数为 **1**。
- **P1／C：有活 worker 时，全量对账不可达。** `src/codist/supervisor_wake.py:120` 在遍历在飞集合前直接返回。构造 T01/X 已在飞且被新 activation 淘汰、T02/Y 仍由 `self.active` 正常持有：连续两次公开 `tick` 都是 `in_flight`，`_consume=0`，但也**没有暂停、没有拒绝日志**。最小修法：先对账其他本地在飞 ID，再走活 worker 快路径；排除确由活句柄持有的 Y，并保持预算恢复只在无活句柄时执行。内存改写后，同一输入得到 `wake → paused`，发布 **1** 次、拒绝日志 **1** 条、消费 **0** 次。
- **P2／测试缺口：`:581` 没有证明它声称的折叠前态。** `tests/test_m10_dispatch_wiring.py:581` 确实走真实评审、阻塞、解封和验收；但收到 `review.requested` 后，resident 折叠读出的仍是 **`completed`**，不是 `reviewing`。只破坏“源状态为 reviewing 时允许 blocked”的判据，这个正例仍可绿。最小修法：先用合法 `blocked → unblocked(to=reviewing)` 建立前态，**断言折叠结果为 `reviewing`**，再追加第二次阻塞、解封并验收。
- **P3：无。** D、已裁定的三条 P2、actor、`_stray`、ratchet 例外及既有 K2 均未重开。

**关闭证据**

| 项 | 裁定 | 原码与内存变异结果 |
|---|---|---|
| B：终态与解封 | **部分关闭** | `accepted → unblocked`、`accepted → blocked → unblocked` 均保持计数 1；删 `judge:384`，后者变 2。原码对加入 `repairing` 的反例也变 2。另测真正的 `reviewing → blocked`、`repairing → blocked`、`blocked → blocked`，结果均为 `blocked`。`skipped` 是终态，但有授权的 deferred skip 可以由专门的 `task.resumed` 恢复为 `pending`，不等于允许 `skipped → blocked`。 |
| C：在飞对账 | **部分关闭** | **冷恢复第三排列**：T01/X、T02/Y 同时在飞且都被各自的新 activation 淘汰。首次只为 X 发 `WAKE_INVALID`，带 ID、target、原因；第二次 `paused`，两轮共一包、一条拒绝日志、零消费。移除对账循环后变为两次 `in_flight`。另测已结束并退役的 X 留有旧提案、Y 在飞：不唤醒；去掉 `wake:134` 的退役过滤才误发 `propose_pending`。有活句柄的反例见 P1。 |
| E：结束类型与排空 | **关闭** | 账本先落 `ended(killed)`：恢复走 `confirm_killed`，不走 `complete_run`；抹平结束类型即错成 `completed/paused`。预算先为 `killed`、最后一项已 `reconciled`：两 tick 只排空一次，run 保持 `killed`；删 `wake:124` 的已 killed 分支，duty 留在 `draining_to_pause`。普通成功恢复为 `completed`。 |
| E：请求不等于确认 | **关闭** | 只有 `pending_action=kill`、没有 ended：两 tick 不改预算；把 pending 当 killed 的变异会多调一次 `confirm_killed`。DSH 无信封只发 `remote_unconfirmed`，不结清；删信封保护后，**唤醒理由仍对，`complete_run` 却从 0 次变 1 次**。 |
| A：零退出码 | **关闭** | 旧 A=`returned/1`、B=`ready_to_accept/0` 时 B 可结算；两个零退出码候选则拒绝歧义。删零码条件，前者从 `True` 变 `False`。缺键不是第三种合法候选：对 `outcome="returned", excerpt={}` 且**无 `exit_code` 键**的记录，真实只读 schema 校验报 `PayloadSchemaError` 缺必填键；绕过校验直送折叠才是 `KeyError('exit_code')`，公开 tick 转 `WAKE_INVALID`，**不是归属歧义**。只读扫描本仓当前段，139 条 `dispatch.ended`，缺键 0 条。 |

**四处腾行**

| 承载行 | 裁定与依据 |
|---|---|
| `src/codist/supervisor_judge.py:365` | **语义等价。** 还原为两行后逐例比较：普通激活不写边界；关闭后旧请求因 pin 失效被拒；同图关闭再重开，旧请求因边界晚于请求被拒。 |
| `src/codist/supervisor_wake.py:247` | **语义等价。** 本地已结束 future 的调用轨迹为 `ended(killed) → 读预算 → 排空 duty（如需要）→ confirm_killed → request_stop`。future 尚未结束时只返回 `reclaiming`，不记 ended、不确认。停滞分支去掉的显式 `clear_wake=True` 与预算 API 默认值相同。 |
| `src/codist/supervisor_wake.py:266` | **语义等价。** 无动作或只有其他动作均不追加；只有匹配 X 的 `record_ended` 才按原请求 target 和 X 追加一次。 |
| `src/codist/supervisor_wake.py:271` | **语义等价。** 有路径传单元素列表；缺键和空串均回退到 `run/supervisor/ops.jsonl`。DSH deferred 仍在此前分流。 |

**十处测试的真假**

下表行号均属 `tests/test_m10_dispatch_wiring.py`。区分的是**目标断言**走了哪条生产路径，不把夹具准备阶段碰过 `tick` 算成分支覆盖。

| 行 | 实际路径；删线后还能否绿 |
|---|---|
| `:500` | 目标断言直接调 `resident_attempts`。能杀零码过滤变异，不能证明 `_tick` 使用了折叠结果。 |
| `:518` | 目标反例直接调真实 `_advance`，不是从公开 tick 重放异常后缀。能杀直接终态阻塞保护的删线，漏掉 `repairing` 中间帧。 |
| `:581` | 真 `tick → _tick → _advance`，真实验收；删终态阻塞保护仍绿。其 `reviewing` 前态问题见 P2。 |
| `:629` | 真 `tick → _tick`；`publish`、`_consume` 是包装观察。能杀孤儿循环删线，但夹具显式 `service.active = None`，所以活 worker 快路径漏检仍绿。 |
| `:712` | 真 tick、真提案扫描。能区分 ended 和 retired；删 C 的孤儿循环仍绿，不是全量对账证明。 |
| `:830` | 夹具用真 reconcile plan 后手工落 ended；随后真 tick、真 Budget。兄弟任务的 `_advance` 被替成直接追加 accepted，因此能证明预算恢复，不能证明该兄弟的制品验收。 |
| `:855` | 夹具预置 `ended(killed)`；真 tick、真 Budget，`confirm_killed`、`complete_run`、排空调用均受观察。能杀 killed 被归为 completed 的变异；不覆盖活进程 `_poll`。 |
| `:858` | 夹具先确认 killed，再落 reconciled；真 tick、真 Budget。能杀“预算已 killed 时不排空”的删线，不证明谁最初确认 kill。 |
| `:896` | 真 tick、真 Budget 的负例。把 pending 错当确认会红；**整段删除持久结束恢复仍绿**，因为本例本应无动作。 |
| `:908` | 真 tick、真 Budget 的 DSH 负例。删信封保护，预算断言会红，单看 `remote_unconfirmed` 仍绿；整段删除恢复接线也仍绿。 |

**容量结论**

按物理行和换行字节独立复算：`judge` **706/706**，`wake` **400/400**。两项最小改法均在内存中替换、编译并重放各自反例：B 改写现有守卫，仍为 **706**；C 移动既有快路径并收紧条件，仍为 **400**，`_tick` 本身也是 **54 → 54**。所以**差 0 行，不必再压缩无关分支，不必改 `supervisor_budget`**。这是反例和容量证明，不是已落地的补丁。

**验证边界**

使用 `python -B` 的一次性内存事件表、追加端、预算快照和 wake/ops 记录器；保留真实 `tick/_tick`、resident 折叠、关键 `_advance` 追加前复检及 Budget 状态转移，制品和通道 I/O 用替身。未运行整套测试，未启动真实 worker/DSH，未验证磁盘崩溃原子性。遵守只读要求，**未改文件、未写账本，也未覆盖已有的 `dispatch/DRW-0054/T01/report-r7.md`**；本回复即评审正文。