**暂不受理。** 显式目标确实接到了真实 `worker.prepare`，但首次派工成功不代表后续 tick 能收口：清单失配时会漏管在飞任务；即使清单不变，任务完成后也可能进不了评审。另有三处新测试在关键生产行为被改坏后仍会绿。

**P0：无。** PRD rev51 与图纸 rev1 的机器块哈希均与题面一致。按题定的文件硬顶复算：`supervisor_wake` 398→400（+2）、`supervisor_preview` 399→400（+1）、`worker` 457→452（−5）、`supervisor_judge` 506→546（+40）、新测试 109/110，均未超限。

**P1：五项。**

1. **已启动派工的轮询和收口仍依赖清单、`current_task`。** `src/codist/supervisor_wake.py:138` 在检查暂停包和在飞运行前读取清单，`src/codist/supervisor_wake.py:146` 又在 `_poll` 前返回。只读内存复核：旧里程碑 `done` 且已有活动运行时，清单缺失或变为 `[]`，结果均为 `None`、`_poll` 调用 0 次；畸形清单则先抛 `E_FIELD_OUT_OF_RANGE`。**不改清单也有断点**：`src/codist/supervisor_wake.py:314` 写入 `task.completed` 后，`src/codist/next.py:323` 不再返回现行任务；下个 tick 无候选，无法走到 `src/codist/supervisor_wake.py:317` 发起评审。最小修法：把“能否新派”与“处理已派运行”分开；后者用已验证的 dispatch、旧 pin 和账本状态继续轮询、收口，不补激活、不授予新写权。用离线结果驱动到 `task.accepted`，同时断言只启动一次。
2. **包装器发现漂移时，通道可能已经探过。** `src/codist/supervisor_preview.py:389` 调真实 `prepare_fn`，其中 `src/codist/worker.py:288` 已执行 `channel_adapter.probe`；返回后，包装器才在 `src/codist/supervisor_preview.py:390` 复核 pin、任务和 guidance，并在 `src/codist/supervisor_preview.py:395` 比对提示词。复现要点：首次绑定有效，在第二次绑定检查前改变 guidance；结果是拒绝启动，但不是零探针。候选 revision 在 judge 处被拒的用例覆盖不到这个窗口。最小修法：常驻路径先完成不探通道的准备和包装器复核，通过后再选组探针；为这处漂移断言探针、启动均为 0。
3. **`forwards_target` 未证明目标来自选择器，而非普通路由。** 去掉 `src/codist/supervisor_wake.py:181` 的显式传参，会打红 `tests/test_m10_dispatch_wiring.py:72`；删掉 `src/codist/worker.py:236` 的收敛守卫，会打红 `tests/test_m10_dispatch_wiring.py:69`。但把 `src/codist/supervisor_wake.py:147` 改成始终取普通 `route_fields`，两个正例仍绿：夹具虽选中后继图 `DRW-0002`，普通 dispatch 的目标和显式目标却都是 `DRW-0001/T01`，已用真实 `route_fields` 复核。另外，在发射前复制匹配行，`tests/test_m10_dispatch_wiring.py:73` 也测不出，因为它只比较包装器之后的对象。最小修法：记录纯选择器实际返回的行，与包装器、worker、judge 逐一比对象身份；另断言命中时 wake 层没有取普通目标。现有 `tests/test_m10_dispatch_wiring.py:64` 的确跨两个 tick 检查一次启动，这一点成立。
4. **`denial_does_not_launch` 没锁住无候选时的原分流。** 改坏 `src/codist/supervisor_judge.py:339` 的版本拒绝，会打红 `tests/test_m10_dispatch_wiring.py:87` 的 `revision mismatch` 断言；但把 `src/codist/supervisor_wake.py:149` 的路线不一致拒绝改成静默 `return None`，错行场景仍绿，因为 `tests/test_m10_dispatch_wiring.py:85` 丢弃了 tick 返回值。三个反例都只跑一轮，也未直接监视启动入口。最小修法：分别断言“缺行且 `done` → 原分流”“错行且后继图生效 → 原路线不一致唤醒”“匹配但 revision 漂移 → 本轮拒绝记录的 `data.code == E_FIELD_OUT_OF_RANGE`”；重复 tick，并监视 `service.start`、探针及派工事件增量。**不能把前两种也要求成 `E_FIELD_OUT_OF_RANGE`**，否则反而改掉了无候选合同。
5. **`rejects_invalid_list` 未证明结构化原码和严格排序。** 删除 `src/codist/supervisor_judge.py:287` 的重复检查，会让重复行到达 prepare，打红 `tests/test_m10_dispatch_wiring.py:108`；但把 `<=` 弱化成 `==`，现有输入没有“不同键逆序”，仍绿。`tests/test_m10_dispatch_wiring.py:51` 又只在整份日志搜字符串：内存复核中，结构化 `data.code` 已改成 `E_SUPERVISOR_WAKE_INVALID`，只因 `reason` 含原错误码，该断言仍通过。最小修法：补不同键逆序输入，解析**本 tick 新增**的 `supervisor.wake.rejected` JSON 行，分别核对 `data.code` 和路径，并直接断言零启动。

**其余核对**
- **真实接线成立。** `src/codist/supervisor.py:383` 将已验证事件和活动 pin 交给 wake；`src/codist/supervisor_wake.py:140` 先收集 facts，再选候选，早于 `src/codist/supervisor_wake.py:144` 的阶段分流。`src/codist/supervisor_judge.py:299` 用旧 pin 与现行任务定位，并校验合同 revision/hash。匹配后经原未决信号、在飞、终态、熔断和 lease 路径；`src/codist/worker.py:250` 把同一行送到 judge 和收敛守卫。常驻 worker 不重读、不重新解析；普通 CLI 仍从 `_prepare` 进入，双目标旗标仍互斥。
- **安全读取成立。** `src/codist/supervisor_loop.py:285` 只以 `None` 表示缺失，检查链接、越界、类型、大小与文件身份；`src/codist/supervisor_wake.py:139` 将不可读转成原码拒绝。这里的问题是读取抢在已派运行的轮询之前，不是把不可读当成缺失。
- **C-02 至 C-11 不是空断言。** C-02～C-06 分别核对实际 fake 派工、冻结与写集漂移、`@2` 第九码入账及简报、旗标互斥、`@1` 历史回放及非法版本拒绝，对应 `tests/test_m10_redispatch.py:82`、`:107`、`:171`、`:313`、`:317`。C-07～C-11 另核对链接零探针、真实首次启动及生命周期、无绑定完成包拒绝、提示词字节一致、提示词漂移拒绝；它们不能替代显式重派的后续 tick 收口用例。
- **写权未见越界。** 施工日志 `dispatch/DRW-0054/T01/console-r1.log:8161`、`:8257`、`:8816`、`:8871` 的成功源码补丁只涉及声明的四源一测，另有规定的 `report.md`。共享工作区另有既存脏项，不能据当前 `git status` 归给 T01。任务差分未见新增事件、队列 schema 或第二份 `current_task`。本次只读，未写文件、未跑整套测试；上述内存复核不冒充完整离线轮次。

**P2 / P3（不阻塞受理）：无。**

暂不受理（阻塞项：P1-1 已派运行失管与收口中断；P1-2 漂移拒绝晚于探针；P1-3 显式目标来源未锁定；P1-4 无候选分流未锁定；P1-5 清单原码与排序断言可假绿）。