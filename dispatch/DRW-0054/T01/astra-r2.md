**结论：五条原 P1 中，P1-3、P1-4、P1-5 关闭；P1-2 的生产探针时序关闭，但有一处签名兼容缺陷；P1-1 只修通了单任务正常路径，尚未关闭。** 删清单后确实能只启动一次并走到受理；阻塞的是，换一个派工人、任务或图纸版本，收口就可能落错对象。

**P0：无。**

**P1：三项阻塞**

1. **A｜冷启动能替其他 actor 收口。** `src/codist/supervisor_judge.py:312` 确实核对完整 actor，但它不是唯一入口。`src/codist/supervisor_wake.py:135` 挑孤儿运行只看同图和 `run_id`，随后在 `src/codist/supervisor_wake.py:144` 直达 `_terminal`；普通路由的 `src/codist/supervisor_wake.py:165` 也不查 actor。只读内存复现：同图放入 `codist.dispatch` 发起的 `requested/started`，运行真实 `_tick`、拦截消费和终态调用，结果是 `_consume` 被调一次，送入 `_terminal` 的仍是 `codist.dispatch`。**最小修法：**在消费回执和推进任务前共用同一条所有权判据；外部在飞运行可以阻止新派，但不能由这里收口。补冷启动、已结束两种外部 actor 反例，断言零消费、零任务事件。
2. **B｜旧 pin 的证据能受理到新版本。** `src/codist/supervisor_wake.py:278` 取派工时 pin 是对的；缺的是与**本轮** pin 的比较。`src/codist/supervisor_wake.py:330` 写任务事件不带 revision，`src/codist/supervisor_wake.py:371` 的 HEAD 检查也抓不到 **tick 开始前**已发生的升版。内存复现：rev1 已完成并请求评审，只激活图 rev2、不重新激活 T01；真实 `_terminal → _advance` 在证据读取和账本写口替身下，读取 rev1 任务块，返回 `accept`，写口收到无 revision 的 `task.accepted`。同 revision 的 `close → reopen` 也未隔断旧请求。**最小修法：**历史 pin 用于验旧证据；推进任务前另核当前 pin 和派工后的关闭／重开边界，并在写入时复核。两种反例都应断言不执行旧闸门、不写受理。
3. **C｜“全图最后一派”不等于“该收口的一派”。** `src/codist/supervisor_judge.py:311` 先取全图最后一条，再于 `src/codist/supervisor_judge.py:317` 判断任务状态。内存复现：T01 已 `completed` 待评审，T02 后派再 `blocked`，选择器返回 `None`；`skipped` 同样被排除。它不会把 T02 的回执写给 T01，却会把 T01 遮住；无清单且 `done` 时，后续 tick 也找不回它。反向还有误收风险：`src/codist/plan_model.py:22` 把所有 `task.unblocked` 都折成 `active`，实测 `to=repairing` 也重新命中旧派工，而 `src/codist/ledger_view.py:85` 明确认实际 `to`。**最小修法：**按任务、派工和激活轮次筛出尚可收口的请求，再确定顺序；复用能区分 revision 和 `unblocked.to` 的状态折叠。补“T02 不可收口但 T01 仍可收口”和“恢复到 repairing 不重放”两个反例。

**P2：一项。** `src/codist/supervisor_preview.py:391` 把“参数名叫 `pre_probe`”当作“可用关键字传入”。可选的同名位置专用参数（`pre_probe=None, /`）原本可以不传，现会收到关键字并抛 `TypeError`，已用内存调用确认。最小修法：只认同名的 `POSITIONAL_OR_KEYWORD`、`KEYWORD_ONLY`，或真正的 `VAR_KEYWORD`；补一个位置专用参数的兼容用例。真实 `worker.prepare` 不受此缺陷影响。

**P3：无。**

**五条原 P1 的红／绿证据**

| 原项 | 改坏哪里，会红在哪里 |
|---|---|
| P1-1：部分关闭 | 短路 `src/codist/supervisor_wake.py:132`，删清单后的 `complete` 断言 `tests/test_m10_dispatch_wiring.py:177` 红；删 `src/codist/supervisor_wake.py:146`，`done` 后的 `reviewing` 断言 `tests/test_m10_dispatch_wiring.py:185` 红。正常链确实保留未决信号、argue、repair、P2 handoff 和闸门，没有直接写受理。`tests/test_m10_dispatch_wiring.py:187` 检查受理后不重放，`:188` 检查只启动一次，`:195` 检查无新增激活或授权；这些断言不覆盖阻塞项 A–C。 |
| P1-2：时序关闭 | `tests/test_m10_dispatch_wiring.py:205` 在真实 worker 的 `_config` 阶段改写 guidance，发生在首次校验之后。移除 `src/codist/worker.py:301` 的复核，后置校验仍会拒绝启动，但探针已被调用，`tests/test_m10_dispatch_wiring.py:52` 红。CLI 不传钩子仍在 `src/codist/worker.py:290` 按原顺序选组；注入路径在复核后选组，无可用组仍由 `src/codist/supervisor_wake.py:190` 返回 `channel_deferred`。 |
| P1-3：关闭 | 把 `src/codist/supervisor_wake.py:153` 改成总取普通路由，调用发生在 prepare 前，`tests/test_m10_dispatch_wiring.py:77` 红，即使两个目标字符串碰巧相等也能抓住。把 `src/codist/supervisor_wake.py:170` 的匹配行复制后再传，`:95` 的 judge 身份断言及 `:100` 的包装器／真实 worker 身份断言能区分副本。 |
| P1-4：关闭 | `tests/test_m10_dispatch_wiring.py:119` 确实重复 tick，`:120` 监视真实启动入口。缺行且 `done` 要求两次 `None`、无包；错行且后继图生效要求路线不一致唤醒且无拒绝日志，把 `src/codist/supervisor_wake.py:155` 改为静默返回会打红测试 `:124`；版本漂移才要求本轮日志的 `E_FIELD_OUT_OF_RANGE`。三路没有混码。 |
| P1-5：关闭 | `tests/test_m10_dispatch_wiring.py:158` 输入不同键的逆序行；把 `src/codist/supervisor_judge.py:287` 的 `<=` 改为 `==`，非法清单进入 prepare，测试 `:163` 红。`tests/test_m10_dispatch_wiring.py:48` 从本轮字节偏移解析 JSONL；只篡改 `src/codist/supervisor_wake.py:122` 的 `data.code` 或 `data.path`、保留 reason，分别打红测试 `:57`、`:60`。 |

**其余核对。** `src/codist/supervisor_wake.py:129` 先查已有唤醒包，不会因坏清单误拒或新派；无包、无待收口运行时，`:147` 仍读清单，C-12 的拒绝成立。失败终态在 `done` 会首次唤醒，但**不是每 tick 重发**：包仍在时下一 tick 暂停；若只删包、不改变失败事实，则会再次唤醒。`src/codist/supervisor_judge.py:328` 的信号判据与原 `_open_signal` 逻辑等价。独立复算四个源码行数分别为 **400/400、400/400、458/477、581/706**。

本次未改文件、未写账本、未跑整套。四组绿灯和 C-01 至 C-12 的退出码见 `dispatch/DRW-0054/T01/console-r2.log:6280`、`dispatch/DRW-0054/T01/console-r2.log:6307`；九个定点变异均为断言失败而非运行错误，见 `dispatch/DRW-0054/T01/console-r2.log:6211`。这些是真红／真绿，但没有验证上述三个收口边界。

**暂不受理（阻塞项：P1-A 外部派工被代收；P1-B 旧 pin 跨版本或重开受理；P1-C 跨任务漏收及错误状态重放）**