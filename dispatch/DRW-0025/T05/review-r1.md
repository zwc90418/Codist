**结论：fail。** 静态评审发现 5 项 P1、2 项 P2。正常验收链保留了 `review.requested`，验收与下一次派工也分属不同 tick；阻断点在于门禁结果的来源，以及在途任务遇到重启、风险记录或暂停时的行为。本次只读，未运行测试、未改文件、未写账本。

**P1**
1. **未执行的门禁也能被认作全绿。** `src/codist/worker.py:226` 让受审 worker 自己写 `gate-results.json`；`src/codist/worker.py:248` 核对命令文本、自报退出码和输出文件哈希，`src/codist/supervisor_wake.py:305` 再用同一来源复算。即使某条注册命令从未执行，这两份收据也可以一致。哈希能发现输出被改，不能证明该命令产生了输出；其余条件满足时仍可自动验收。依据：T05 `expected[X-01]`「核验全绿」，`drawings/DRW-0025.md:1501`。
2. **冷启动后迟到的终态信封不会被消费。** 启动对账若先于 `.done.json` 且进程为存活或未知，会保留在途记录。此后新 `WakeService` 没有本地 `active`，每个 tick 都在 `src/codist/supervisor_wake.py:163` 返回 `in_flight`，不再查信箱。即使下一 tick 前合法信封已到，也不会推进 `completed`。现有重启用例在重启前就已读到信封。依据：AC-200/c1「一个 tick 内识别 .done.json 并推进首个合法动作」，`prd/PRD-0001.md:5712`。
3. **DSH 未确认终止时，重启可能并发重派。** `src/codist/supervisor_wake.py:360` 登记的是督导自身 PID，不是远端 worker。督导在 DSH 已接单、信封未到时退出，新督导会把旧 PID 死亡用于启动对账（`src/codist/supervisor_loop.py:339`）；写入 `dispatch.reconciled` 后，`src/codist/supervisor_wake.py:171` 只检查 `ended_ids`，仍为 `active` 的任务会再次 `_launch`。正常静默分支虽明确暂停，恢复路径却没有同一保护。依据：AC-200/c4「被回收进程树并切次优组」；本地督导死亡不是远端进程树已回收的证据，`prd/PRD-0001.md:5712`。
4. **无关风险 note 会在 worker 完工时造成误暂停。** 若 `affects_current=false` 的合法 note 落在 worker 前后两次快照之间，`src/codist/worker.py:58` 纳入保护范围的账本文件会改变；`src/codist/worker.py:328` 随即把本应成功的终态判为禁写违规，督导收到 `failed` 后生成唤醒包。`tests/test_supervisor_wake.py:230` 只检查强制 `future.done() == False` 的当下，未让无关 note 这个对照单独走到完工。依据：AC-200/c2「无关 note 作为对照不触发」，`prd/PRD-0001.md:5712`。
5. **软预算或风险暂停后，仍在运行的进程树失去静默监督。** 唤醒包一旦存在，`src/codist/supervisor_wake.py:118` 每个 tick 都提前返回，不再进入 `src/codist/supervisor_wake.py:228` 的回收判定。例如 20 秒触发软预算时不应立即杀 worker，但若它随后静默至 300 秒，也不会由 `stall_timeout_s` 收回。暂停新业务动作不应同时停止监督已持有的进程树。依据：REQ-174「软预算/返工/风险note/stage=close写wake_packet.json暂停」及「stall_timeout_s(300s)静默回收切组」，`prd/PRD-0001.md:2150`。

**P2**
1. **受支持的旧通道配置无法生成合法 `dispatch.requested`。** 旧 worker 组将 `timeout_s` 解析为 `None`（`src/codist/agents_config.py:237`），通道执行器有默认超时，但新派工入口直接把 `None` 填入事件（`src/codist/supervisor_wake.py:357`）。`ledger_shapes` 要求整数（`src/codist/ledger_shapes.py:209`），因此就绪任务会在请求落账前暂停。应使用生效超时，而不是放宽账本形状。依据：REQ-174「再分tick派下任务」，`prd/PRD-0001.md:2150`。
2. **明确要求返工的失败报告被分成了通用错误。** `src/codist/supervisor_wake.py:316` 先执行只允许通过结论的 `_release_basis`，之后才检查阻断 finding。于是合法的 `conclusion=fail` 报告到不了 `repair` 分支，而是生成 `E_SUPERVISOR_WAKE_INVALID`，且通用异常处理丢失任务目标。它没有误验收，但督导拿不到正确的返工原因和对象。依据：REQ-174「返工/风险note/stage=close写wake_packet.json暂停」，`prd/PRD-0001.md:2150`。

**已核实的部分**
- 正常生产路径中，`requested/started` 的 `run_id` 位于 `runner` 内；有完整证据的 `ended` 绑定 `receipt`、`review`、`task_id` 和信封哈希。`test_report_changed_after_reviewing_fails_closed` 确实改动报告字节并断言没有 `task.accepted`。
- 正常动作顺序是 `task.completed` → `review.requested` → `task.accepted` → 后续 tick 激活、派工；该推进路径没有新增评审通道或 Agent 督导调用。PRD 的 AC-200 实际只列 c1–c4；单动作链按 T05 的 C-06 原文核对，见 `drawings/DRW-0025.md:1475`。
- 三类 pending 信封、软预算、风险 note 和 `stage=close` 均有写包路径。Push 失败有 Pull 包和 `ops.jsonl` 记录；未配置 DSH 会话时跳过 Push。299/300 秒负正例确由注入时钟驱动，不靠实际等待 300 秒。
- 未见相对 `HEAD` 修改 `ledger_core`、`ledger_shapes` 或删除既有测试断言。三个受行数约束的模块分别为 `supervisor_wake.py` 400 行、`supervisor_loop.py` 400 行、`supervisor.py` 398 行。

```json
{"verdict":"fail","p0":0,"p1":5,"p2":2,"p3":0}
```