FAIL

DRW-0059 rev2 / T02 / REQ-204 / AC-230 当前工作树独立评审发现 **4 项 P1、1 项 P2**。P0、P3 未发现。C-04、C-05、C-06 的督导回执均通过。阻断项涉及这三条用例未覆盖的事件序列。

### P1

1. **`BIZ_AC_MISMATCH` · 六维键正确，但折叠会接受内部坐标矛盾的历史记录。** `terminal_proposal_id` 确实散列全部六维，六种单字段错键在裁决入口都会被拒。问题在生成键之前：任务取自 `requested.target`，未核对请求中显式的 `task_id`；运行取自请求，未核对结束摘录已经指向的信封。在内存中分别改变一个事实，将请求的显式任务改为 T02、保留目标 T01，或将结束信封从本轮 `r1.done.json` 改为 `r2.done.json`，两次折叠都返回 `granted`。最小修法是在生成可裁决标识前核对已有的任务和运行来源，出现矛盾即暂停；在写入口把用于证明终态的信封路径及摘要与 `ended.excerpt` 比对。补测应改变源事件字段并保持裁决键正确。[supervisor_resume.py:89](F:/codist/src/codist/supervisor_resume.py:89) · [supervisor_resume.py:124](F:/codist/src/codist/supervisor_resume.py:124) · [supervisor_authority.py:383](F:/codist/src/codist/supervisor_authority.py:383)

2. **`BIZ_AC_MISMATCH` · 一次终态获准会掩盖同轮另一条未决提案。** 在同一请求和结束事件之间放入 `continue` 与 `repair` 两条不同 ID 的 `proposal.raised`，只批准六维终态键。内存复核中，既有 `open_dispatch_signal` 返回 `propose_pending`，经 `terminal_signal_history` 过滤后返回 `None`。`_tick` 的两次派工前检查都使用过滤后的历史，因此独立的 `repair` 提案失去阻断作用。对照中的未关闭 `risk` note 仍返回 `risk_note`，结束序号之后的新提案也保留。最小修法是只排除能够归属本次终态裁决的提案；有多条且归属不明时保留暂停，并在测试中断言零新派工。[supervisor_resume.py:169](F:/codist/src/codist/supervisor_resume.py:169) · [supervisor_wake.py:132](F:/codist/src/codist/supervisor_wake.py:132) · [supervisor_wake.py:161](F:/codist/src/codist/supervisor_wake.py:161)

3. **`BIZ_AC_MISMATCH` · 修复图临时抢占后，原终态永久失去裁决入口。** 主图 A 暂停，已登记的修复图 B 激活后关闭，A 恢复为原图版、原任务。折叠扫描到 B 激活时就提前返回，读不到 B 关闭和之后的合法裁决。内存复核中，同一六维裁决在普通历史上返回 `granted`，加入这对抢占事件后返回 `paused`，且 `proposal_id` 为空；此时重新提交正确键也会被拒。最小修法是分别核对请求、终态和裁决时的所属图版，以及当前任务是否仍是该次激活，允许折叠越过其他图纸完整的抢占与归还。原图换版、关闭重开或任务重新激活仍应失效。[supervisor_resume.py:114](F:/codist/src/codist/supervisor_resume.py:114) · [supervisor_resume.py:188](F:/codist/src/codist/supervisor_resume.py:188) · [supervisor_converge.py:275](F:/codist/src/codist/supervisor_converge.py:275)

4. **`BIZ_AC_MISMATCH` · `pending` 裁决日志恢复时，补写前遗漏当前坐标复核。** 首次请求会校验租约、散列证据、取得账本锁和租约锁、检查幂等键，然后按活动任务复核终态。中断窗口在 `pending` 日志已写、`proposal.decided` 尚未追加之间。如果此时另一请求已写入拒绝裁决，再重试原批准请求，恢复分支会按旧计划补写批准并返回成功，同一终态留下冲突裁决。这个结论来自提交和恢复分支的静态追踪。最小修法是：对尚未落账的 `terminal_resume` 计划，在双锁内用当前已验证事件重新检查该终态仍可裁决；已找到原事件时继续幂等重放。补上该中断窗口的测试，断言拒绝之后没有第二条裁决。[supervisor_authority.py:383](F:/codist/src/codist/supervisor_authority.py:383) · [supervisor.py:245](F:/codist/src/codist/supervisor.py:245) · [supervisor.py:251](F:/codist/src/codist/supervisor.py:251) · [supervisor.py:257](F:/codist/src/codist/supervisor.py:257)

### P2

1. **`BREAK_UNDECLARED_FILE` · `supervisor_authority.py` 的写入口接线有必要，但当前改动扩大了通用裁决的拒绝范围。** 该文件在 T02 的声明之外，合同的禁止写集未列入它，实测相对 HEAD 为 400 → 400。AC-230/c2 要求错配输入在写入前返回 `E_FIELD_OUT_OF_RANGE`，所以现有持租约写入口需要接入六维校验；只改 wake 消费端无法履行这条合同。当前改动还会让普通裁决拒绝所有以 `terminal:` 开头的 ID，例如此前可用的 `terminal:manual`。最小修法是把专用校验留在终态动作分支，通用路径只防止使用实际的终态键格式，并用普通提案 ID 锁定原行为。该未声明文件的 scope 裁定留给督导。[supervisor_authority.py:383](F:/codist/src/codist/supervisor_authority.py:383) · [supervisor_resume.py:205](F:/codist/src/codist/supervisor_resume.py:205) · [图纸声明:413](F:/codist/drawings/DRW-0059.md:413) · [合同:21](F:/codist/dispatch/DRW-0059/T02/prompt.md:21)

### 其余核查结果

- **AC-230 的三条登记用例有实质覆盖。** 它们经过 `supervisor.main`、真实测试账本和假 worker 通道，检查无裁决及拒绝时零新派工、重复请求只落一条裁决、获准后产生新的 dispatch/run ID，以及后继对账后重启仍只有两条总请求。旧 `dispatch.ended` 同时按事件唯一性和账本原始行字节核对。未发现 `skip`、`expectedFailure` 或削弱既有断言。[测试入口:49](F:/codist/tests/test_supervisor_resume.py:49) · [旧事件断言:91](F:/codist/tests/test_supervisor_resume.py:91) · [后继对账断言:137](F:/codist/tests/test_supervisor_resume.py:137)
- **既有回执与本次结论相容。** 三份督导回执各运行一项并记录 `OK`。worker 诊断中三项变异分别使对应测试变红。按失败名和错误名比较，最终回归相对基线没有新增项，基线为 40 项、25 失败、3 错误，最终为 43 项、25 失败、2 错误。[C-04](F:/codist/dispatch/DRW-0059/T02/run/supervisor-C-04.out:1) · [C-05](F:/codist/dispatch/DRW-0059/T02/run/supervisor-C-05.out:1) · [C-06](F:/codist/dispatch/DRW-0059/T02/run/supervisor-C-06.out:1) · [变异记录](F:/codist/run/workers/b59914c20ee940ebb283a7e00ae52bd3/mutations-fake-temp.out:1) · [最终回归](F:/codist/run/workers/b59914c20ee940ebb283a7e00ae52bd3/regression-final-fake-temp.out:1387)
- **结构与行数符合约束。** `supervisor_resume.py` 208 行、`supervisor_wake.py` 400 行、`supervisor_authority.py` 400 行、测试 149 行，两个既有文件净增均为零。未发现新增账本事件类型、任务状态、队列 schema 或历史回填。`terminal_resume` 的角色检查只允许 supervisor。`_finish_terminal` 保留预算收尾、已有停滞计数清零和暂停包优先顺序；`_settle` 保留 DSH 未确认终态的优先暂停。派工准备后和请求写入锁内均检查账本头。[角色检查:259](F:/codist/src/codist/supervisor_authority.py:259) · [终态结算:172](F:/codist/src/codist/supervisor_wake.py:172) · [收尾:251](F:/codist/src/codist/supervisor_wake.py:251) · [锁内检查:386](F:/codist/src/codist/supervisor_wake.py:386)

本次直接评审当前工作树，未使用 stale 清单或 aborted 自评作为依据。仅做只读检查和内存中的纯函数复核，未运行测试套件，未写 Git。会话文件系统为只读，`dispatch/DRW-0059/T02/astra-r1.md` 未落盘。