**结论：fail。** 七项定向用例都能在代码中找到对应断言，`22..28` 的已有回执也都记录退出 0；但仍有 2 项 P1、1 项 P2。以下是只读静态复审结果：未运行测试、未改文件、未写账本。

**P1**
1. **门禁确实由督导复跑，但正式图纸的全绿任务反而无法完工。** `src/codist/process_tree.py:13` 启动真实子进程并返回 `returncode`；`tests/test_supervisor_wake.py:209` 也确实断言了 worker 报 0、实跑为 7、未写 `task.completed` 或 `task.accepted`。问题在于 `src/codist/supervisor_wake.py:301` 不区分 red 与 green，把所有步骤都放在完工态复跑。T05 的 C-01 与 C-02 **命令完全相同**，前者要求实现前断言失败、退出 1，后者要求实现后退出 0（`drawings/DRW-0025.md:1420`、`drawings/DRW-0025.md:1431`）。正确实现会在复跑 C-01 时因返回 0 被暂停，无法满足 AC-200/c1「推进首个合法动作」。定向夹具在 `tests/test_supervisor_wake.py:41` 把整组步骤替换成了单条绿门，因而测不到。历史 red 需要独立可核验的阶段证据，不能要求完工树重现旧失败。
2. **无关 note 在 worker 执行期间不再误伤，但在督导验收期间仍会触发暂停。** `tests/test_supervisor_wake.py:246` 确实把 `affects_current=false` 的 note 插在两次快照之间，并一路断言到 `accept`。遗漏的时序是：督导取得事件快照后开始复跑门禁，此时追加同样一条 note；写 `task.completed` 时，`src/codist/supervisor_wake.py:346` 只比较**整个账本头**，不区分新增事件，随后由 `src/codist/supervisor_wake.py:126` 转成 `E_SUPERVISOR_WAKE_INVALID` 唤醒包。仅此一条无关 note 就足以暂停，违反 AC-200/c2「无关 note 作为对照不触发」（`prd/PRD-0001.md:5712`）。此外，账本追加白名单也不能概括为“只许本任务事件”：`src/codist/worker_receipt.py:79` 对所有 `note.recorded` 放行，只有 `proposal.raised` 核对任务归属。

**P2**
1. **暂停时能回收，但恢复后会漏掉连续静默阈值。** `tests/test_supervisor_wake.py:415` 确实断言：20 秒软暂停、299 秒不杀、300 秒回收并冷却；解除暂停后选第二组。但用例在 `tests/test_supervisor_wake.py:428` 手动删除唤醒包，继续使用**同一个** `WakeService`。真实循环若在包仍存在时再走一个 tick，会因已无 `active` 而退出（`src/codist/supervisor_wake.py:120`）；恢复后 `self.stalls` 从 0 开始（`src/codist/supervisor_wake.py:84`）。第二组再次静默时只计为第一次；若有第三组可用，就会继续派工，而不是按 AC-200/c4「连续异常达阈值唤醒 Agent 督导改配置」（`prd/PRD-0001.md:5712`）。

**其余核对**
- **P1-2 迟到信封：指定场景通过。** 无本地 `active`、未暂停且仍在派工阶段时，先扫信箱，再按在途派发消费（`src/codist/supervisor_wake.py:166`）。`tests/test_supervisor_wake.py:224` 在首 tick 后才放回信封，第二 tick 后检查 `dispatch.ended` 与 `task.completed`、仅一次派发、尚未验收。不是启动前预置信封，也不是所有暂停状态都会继续扫描。
- **P1-3 DSH：通过。** 新 DSH 派发不登记本地 PID，启动对账也不探测旧记录中的 PID（`src/codist/supervisor_wake.py:368`、`src/codist/supervisor_loop.py:339`）。`tests/test_supervisor_wake.py:285` 注入旧 PID，连续重启两次，断言探针未调用、均为 `remote_unconfirmed`、派发数仍为 1。
- **P2-1 旧通道超时：通过。** `None` 改用执行器默认 `MAX_WALL_S`；账本仍要求整数。用例检查的是实际 `dispatch.requested` 的值（`src/codist/supervisor_wake.py:355`、`src/codist/ledger_shapes.py:209`、`tests/test_supervisor_wake.py:304`）。
- **P2-2 失败评审：通过。** 合法报告完成绑定核验后，先将 `fail` 或阻断 finding 分流至 `repair`，再走只允许放行的检查；用例断言了任务目标、finding 原因、报告路径及未推进（`src/codist/supervisor_wake.py:312`、`tests/test_supervisor_wake.py:262`）。

```json
{"verdict":"fail","p0":0,"p1":2,"p2":1,"p3":0}
```