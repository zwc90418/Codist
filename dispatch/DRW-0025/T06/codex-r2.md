结论：**FAIL**  
计数：**P0=0, P1=7, P2=3, P3=0**

**P1**
1. **c3 仍可在没有失联时回收。** `src/codist/supervisor_wake.py:383` 从进程启动起固定计算执行器截止时间，而 `src/codist/supervisor_budget.py:304` 从成功发布唤醒起算宽限。若 `timeout_s=2`、`grace_s=10`、软水位为 20 秒，执行器第 12 秒就会超时，甚至还没发包；`extend` 也不改变这个截止时间。现有真进程测试只证明第 2.3 秒仍存活。应让常驻端成为预算回收的唯一裁决者；若现有执行器接口无法表达，按 R1 裁定报阻塞，不改 `channel_adapter.py`。
2. **自然完成会重新生成无法处理的软预算包。** `src/codist/supervisor_wake.py:294` 先完成预算并清包，`src/codist/supervisor_wake.py:319` 随即按结束时间重新判超限，发布没有 `wake_id` 的 `kill/extend` 包；此时两种命令都会被 `completed` 状态拒绝。应让已自然完成且证据有效的轮次继续验收，并补“等待干预期间自然完成 → 无遗包 → accept”闭环。
3. **发布失败后，常驻循环不能自行重试。** `src/codist/supervisor_budget.py:299` 的两阶段持久化顺序正确，但发布异常会在 `src/codist/supervisor_wake.py:184` 转成另一个占用同一路径的错误包；下一 tick 重试原包时又因冲突失败。此外，`src/codist/supervisor_budget.py:313` 的确认入口不验证磁盘上已有对应包。应保留 `wake_pending` 并单独记录发布错误，重试成功或核实同身份包后才起算宽限。
4. **共享锁没有保护包的身份。** `src/codist/supervisor_budget.py:273` 持锁但无条件覆盖旧包；`:224` 的预算发布路径只比到 `dispatch_id`，不比 `wake_id`。`src/codist/supervisor_wake.py:121` 的拉取还接受重复 JSON 键。应统一严格解析和身份检查，在锁内只重放同一包；合法终态替换也应指明被替换的包。
5. **本地绑定路径仍可假报 kill 成功。** `src/codist/supervisor.py:41` 调用 `cancel()` 后，即使没有 `wait_reclaimed` 也返回成功；`:287` 随即写 `killed`。这里的 `cancel()` 只是设置信号，不是进程树退出或终态记账的证明。独立 CLI 的等待路径已修复；本地路径也应等待同一份常驻端确认。
6. **迟到的命令仍能作用于下一轮，已受理的 kill 也能被撤销。** `src/codist/supervisor_budget.py:322` 和 `:327` 只在调用方提供身份时才校验；旧命令可命中另一轮 `awaiting_intervention`。同一轮中，kill 待确认时仍接受 extend，`:339` 会清掉 `pending_action`。应强制绑定派发、唤醒和幂等键；kill 待确认期间只允许原命令重放。
7. **合法配置可导致先派工、后拒绝预算登记。** `src/codist/supervisor_config.py:58` 接受任意正整数，而 `src/codist/supervisor_budget.py:281` 对基础预算另设一年上限。`src/codist/supervisor_wake.py:234` 已启动 worker，才做这项校验；失败时该派发也不会计入值班熔断。应在写 `dispatch.started`、启动进程前完成一致校验，并保证已启动派发可恢复记账。

**P2**
1. **Windows 删包没有绑定到已验证的文件句柄。** `src/codist/supervisor_budget.py:71` 验证后立即关闭句柄，`:73` 再按文件名删除。父目录虽已钉住，目录项在两步之间仍可能换成另一包。应通过同一已验证句柄删除，并补并发替换时不误删的断言。
2. **状态已提交、清包失败后无法恢复。** `src/codist/supervisor_budget.py:339` 和 `:358` 先抹去 `wake_id`、保存新状态，再删包；若中途退出，幂等重放或重复完成会提前返回，不再清理，常驻端仍会因旧包暂停。应持久化待清理的包身份，重启或重放时按身份完成清理；保留 T05 明确要求的假死切组例外。
3. **超大等待参数可在 kill 已受理后抛出未分类异常。** `src/codist/supervisor.py:278` 只检查 `--wait-timeout-s` 是正整数，`:289` 才转 `float`；一个 400 位十进制整数足以溢出，而此时 `pending_action="kill"` 已写盘。应在受理命令前校验等待上限，越界返回 `E_FIELD_OUT_OF_RANGE` 且不改变状态。

**已核实：** 现有证据确实覆盖 extend 后越过旧水位并推进至 `accept`、独立 CLI kill 后 PID 死亡，以及值班熔断 `pause/continue` 正常路径。指定的 10 份 `.out` 的 SHA-256 均与 `dispatch/DRW-0025/T06/run/gates.log:1` 对应记录一致；`dispatch/DRW-0025/T06/run/01-C-01-red.out:12` 是有效历史红证据。三个生产文件分别为 391、392、392 行，未见所列规模、层导入、业务墙钟或新增错误码违规；`channel_adapter.py` 无改动。本次未修改文件、未运行测试。