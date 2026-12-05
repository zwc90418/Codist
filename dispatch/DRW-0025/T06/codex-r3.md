结论：**FAIL**  
计数：**P0=0, P1=5, P2=2, P3=0**

- **P1｜R2 P2-2：带旧包重启时，真实 CLI 到不了清包逻辑。** `src/codist/supervisor.py:353` 在唤醒包存在时跳过 `design_confirmation()`，也就跳过了首次给 `runtime.active` 赋值的 `facts()`；`src/codist/supervisor.py:358` 随即读取该属性，抛出 `AttributeError`，`flush_pending_clear` 不会执行。应在首次 tick 读取已核验的队列快照，并补“磁盘已有待清包 → 重启 `supervisor run`”回归。
- **P1｜R2 P1-7：已启动派发仍可能漏记预算和熔断计数。** `src/codist/supervisor_wake.py:239` 先写 `dispatch.started` 并提交 worker，`src/codist/supervisor_wake.py:240` 才调用 `start_run`。两者之间退出，或预算落盘失败，都会留下已启动但未计数的派发；预校验不能消除这个窗口。应按 `dispatch_id` 从已提交的启动事件幂等补账，并验证补账后恰好计数一次。
- **P1｜R2 P1-5：本地绑定仍可假报 `killed`。** `src/codist/supervisor.py:43` 忽略 `wait_reclaimed()` 的返回值；例如等待回调超时返回 `False`，下一行仍返回成功，`src/codist/supervisor.py:288` 随即写入 `killed`。应明确回调的确认契约；未获肯定确认时，走常驻端终态等待，不得写成功。
- **P1｜R2 P1-1：一年仍是独立的物理截止时间。** `src/codist/supervisor_wake.py:388` 把 `MAX_BUDGET_SECONDS` 传给非 DSH 执行器，而 `src/codist/supervisor_budget.py:296` 允许软水位本身就等于这个值。此时执行器可在刚到软水位、宽限尚未经过时终止进程。2.3 秒存活证明只排除了旧的短截止。应让执行器支持不设独立截止；若调用侧无法表达，按 R1 裁定申请授权。
- **P1｜DSH 回收：旧软预算包挡住了真实的未确认状态。** `src/codist/supervisor_wake.py:292` 在 DSH 回收后调用 `_remote_pause`，但 `src/codist/supervisor_wake.py:243` 没有传入待替换包的身份。已有本轮 `soft_budget` 包时，`src/codist/supervisor_budget.py:283` 会拒绝替换，最终停机仍留下提示 `kill/extend` 的旧包，而不是 `remote_unconfirmed`。应按本轮 `(dispatch_id, wake_id)` 显式替换，且不把本地桥接进程退出当作远端回收证明。
- **P2｜R2 P1-4：预算发布重试不是等包重放。** `src/codist/supervisor_budget.py:225` 只检查两个 ID，随后覆盖现有包。若第一次包已落盘、确认状态写失败，下一 tick 会以新的时间和现场证据重建包，改写同一 `wake_id` 对应的内容。应保留并确认已发布的原包；同身份而内容冲突时，不应静默覆盖。
- **P2｜POSIX 清包仍有误删窗口。** `src/codist/supervisor_budget.py:121` 核对 inode 后，`src/codist/supervisor_budget.py:122` 仍按文件名删除；两步之间若目录项被替换，删除的是新包。Windows 的同句柄删除已修复。POSIX 应让所有合法替换与删除共用同一把锁，并覆盖最终身份检查后的竞争窗口。

R2 的自然完成、普通发布失败重试、命令身份绑定与待确认 `kill` 排他、Windows 句柄删除、超大等待参数拒绝均已核实。指定的 10 份 `.out` 哈希与 `gates.log` 一致；既有定向收据记录 48 项通过，但未覆盖上述失败路径。本次未改文件、未运行测试。