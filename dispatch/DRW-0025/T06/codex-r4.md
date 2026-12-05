结论：**FAIL**  
计数：**P0=0, P1=4, P2=2, P3=0**

- **P1｜R3 P1-2：快速完成或重启后仍会漏计派发。** `src/codist/supervisor_wake.py:272` 只在 `future` 未完成时进入补账分支。若 `start_run` 首次写失败，worker 在下一 tick 前完成，就会直接消费终态，`dispatches` 仍为 0。重启也有同类窗口：`src/codist/supervisor_loop.py:392` 先对账，已转终态的派发不会进入孤儿补账。应在消费终态或放行下一派发前，按已提交的 `dispatch.started` 幂等补账；回归应覆盖快速完成及启动对账先写终态两条路径。
- **P1｜R3 P1-4：有限执行器截止仍可先于宽限。** `src/codist/supervisor_wake.py:389` 的 `63,158,400s` 大于两个配置上限之和，但 `src/codist/supervisor_budget.py:334` 从**实际发包确认时间**起算宽限，而非从理论水位起算。`src/codist/supervisor_config.py:99` 允许 `tick_s` 大于该执行器截止；此时下一 tick 尚未发包，执行器就可终止进程。现有调用接口不能靠换一个有限整数保证 c3。应按 R1 申请授权，为受督导的非 DSH 执行增加无独立截止模式，贯通 `src/codist/channel_adapter.py:166` 与 `process_tree`，保留显式取消。
- **P1｜R3 P1-5 / P2-1：重启时已有软预算包会短路恢复。** `src/codist/supervisor_wake.py:177` 在磁盘有包、内存无 `active` 时直接停机。若包已落盘而预算仍是 `wake_pending`，重启不会确认原包，CLI 又在 `src/codist/supervisor_budget.py:353` 拒绝介入；若账本是未确认的 DSH 孤儿，也到不了 `remote_unconfirmed` 替换分支。应在停机前按账本和包身份恢复：核验本轮原包，按实际派发状态确认或替换，不动无关包。
- **P1｜本地停滞回收遗留失效介入包。** `src/codist/supervisor_wake.py:288` 用 `clear_wake=False` 完成本轮；`src/codist/supervisor_budget.py:379` 随即清除状态中的 `wake_id`，却留下磁盘上的 `soft_budget` 包。若先达软水位、随后因停滞回收，下一 tick 会被旧包暂停，`kill/extend` 对已完成轮次又均无效。应在完成前按本轮身份清包，再执行通道冷却或发布停滞包。
- **P2｜R3 P2-2：POSIX 还原中断会丢失新包的公开入口。** `src/codist/supervisor_budget.py:121` 可能把外部刚替换的新包移到随机 `.del` 名；若在 `:126` 还原前退出，重启时 `:116` 将原路径不存在视为清理成功，`:297` 随即清除待清标记。应持久化可恢复的暂存身份，重启核对并还原不匹配的包后再清标记；补 rename 后中断的回归。
- **P2｜同版预算快照不兼容。** `src/codist/supervisor_budget.py:206` 在 schema 仍为 `codist/supervisor-budget@1` 时强制要求新增的 `last_dispatch_id`。带旧版 `budget.json` 重启会在首 tick 读状态时失败，尚未进入补账。应兼容读取旧字段集并核对账本，或升版迁移；用缺少该字段的旧快照验证重启。

R3 **P1-1** 的待清包 CLI 路径和 **P1-3** 的否定回执路径已核实修复。指定的 10 份 `.out` 哈希均与 `gates.log` 对应；`dispatch/DRW-0025/T06/run/41-targeted-r5.out:3` 记录 48 项通过。本次未改文件、未运行测试。