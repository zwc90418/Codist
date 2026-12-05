结论：**FAIL**  
计数：**P0=0，P1=7，P2=3，P3=0**

红证据成立：`dispatch/DRW-0025/T06/run/01-C-01-red.out:3` 记录 `actual_exit: 1`，`:12` 是未实现 `intervene` 导致的 `AssertionError`，不是 `ImportError`。其 mtime 为 `15:11:55 UTC`，早于两份实现文件的 `15:19:59`、`15:22:44 UTC`；8 份输出的 SHA-256 均与 `gates.log` 相符。**拒绝验收的原因是绿测没有覆盖真实督导与 worker 之间的调用路径。**

| 严重度 | 位置 | 问题与修复建议 |
|---|---|---|
| P1 | `src/codist/supervisor.py:348` | **真实软水位未接线。** 常驻 tick 仍走 `WakeService`；其 `src/codist/supervisor_wake.py:265` 固定取 `code` 预算，发通用暂停包，不含实时状态和日志尾，也不读取延长后的水位。测试在 `tests/test_supervisor_budget.py:483` 自行读取并传入证据。应在真实派发时按 worker 类型登记预算，由 tick 采集证据并调用同一预算判定。 |
| P1 | `src/codist/supervisor.py:283` | **独立 CLI 可以报告 kill 成功而进程仍活着。** 有预算记录时先写 `killed`，再查本进程私有的 `_ACTIVE_CONTROLS`；查不到仍返回 `ok: true`。`tests/test_supervisor_budget.py:449` 直接调用同进程的 `main()`，掩盖了问题。应把命令交给持有进程树的常驻端，确认回收后才返回成功。 |
| P1 | `src/codist/supervisor.py:356` | **物理超时绕过 c3 双条件。** 实际执行仍在 `src/codist/channel_adapter.py:232` 把 `timeout_s` 直接传给进程运行器；到时可在宽限未过时回收。反过来，三态测试在 `tests/test_supervisor_budget.py:632` 自己调用 `cancel()`，不能证明双条件满足时生产端会回收。应由进程持有者执行双条件判定，用真实执行路径验证三个边界。 |
| P1 | `src/codist/supervisor.py:355` | **值班熔断不控制实际派发。** 常驻路径没有在派发、收尾时调用 `record_dispatch`、`on_inflight_settled`，也没有依 `can_dispatch` 禁止下一轮。域测试虽覆盖 `pause`、`continue` 和 `null`，真实 supervisor 不会因此停派或写报重置。应接到实际派发成功和在途收尾这两个事件上。 |
| P1 | `src/codist/supervisor_budget.py:298` | **未成功通知也开始计算失联宽限。** 先保存 `awaiting_intervention`，再写唤醒包；第二次写失败或中途退出后，下个 tick 不补发，却可按“无人响应”回收。应记录可恢复的待发布状态，确认包已发布后才起算宽限。 |
| P1 | `src/codist/supervisor_budget.py:334` | **共享唤醒包可能被误删或覆盖。** 读取、核对、`unlink` 不是同一原子操作，另一发布者 `src/codist/supervisor_wake.py:150` 不持 `budget.lock`；且 `:332` 未拒绝重复 JSON 键，`:299` 发布时也无条件替换已有包。应统一发布和清除的锁与包版本，严格解析，按同一包身份清除。 |
| P1 | `src/codist/supervisor_budget.py:215` | **符号链接防护存在检查与使用间隙。** 逐级 `lstat/resolve` 后，锁文件打开、临时文件创建和替换仍按路径重新解析；父目录被并发替换时，先前的边界检查不再有效。应固定并验证目录句柄，在同一目录身份下完成读写、加锁和删除。 |
| P2 | `src/codist/supervisor_budget.py:325` | **可解析的大整数仍能写坏运行状态。** 例如 `--extra-seconds 100000000000000` 会被接受并持久化，下次 `worker_budget.py:17` 构造 `timedelta` 时溢出。应在写盘前校验累计有效水位的可表示上限，越界返回 `E_FIELD_OUT_OF_RANGE`，保持原状态。 |
| P2 | `src/codist/supervisor_budget.py:317` | **迟到或重试的干预可能作用于错误轮次。** `--dispatch-id` 可省略，普通 `running` 状态也接受干预；旧包的命令可命中新任务，同一次 `extend` 重试还会重复加秒。应绑定唤醒包版本与派发身份，并以命令幂等键去重。 |
| P2 | `src/codist/supervisor_budget.py:342` | **收尾可覆盖终态并遗留唤醒包。** `complete_run` 可把已 `killed` 或已失联回收的记录改成 `completed`；等待干预期间自然完成时，也不撤销自己的包，后续 tick 仍可能因此暂停。应限制合法终态转移，并仅撤销该轮对应版本的包。 |

其余核查：域判定确实复用 `budget_exceeded` 和注入时钟；未见禁止的层导入、系统墙钟调用或新增错误码。两个生产文件分别为 385、383 行，方法与类成员未见超限；`bool` 不会通过正整数校验。`tests/test_supervisor_budget.py:257` 的既有未知子命令回归断言未被删改。本次仅作只读核查，未运行测试。