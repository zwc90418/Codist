**CONCLUSION: fail**。真实 `check --pair PRD-0001.rev36__ARCH-0001.rev27 --json` 本次返回 `[]`，退出码 **0**。当前 CLI 已拒绝缺省或回退的 `ledger_seq`，但 T0 脚本实际调用的 `write_record` 仍能把这两类记录送到落盘层。以下按当前工作树计数，不把 FIX3 已修的问题重复列为缺陷。

**P0**
- 无。

**P1**
- **直接写入口绕过 `ledger_seq` 校验。** `src/codist/impact_cone.py:165` 的 `write_record` 检查 schema 和覆盖冲突，但新路径直接进入 `src/codist/impact_cone.py:179` 的原子写；`dispatch/M7B/scripts/write_impact36b.py:39` 实际调用此入口。只读验证：以真实 `r2@306` 构造两个内存副本，分别省略序号、改为 `r3@304`；`verify_record` 分别报 `E_IMPACT_SHAPE`、`E_IMPACT_CONE_MISMATCH`，但把原子写替换为内存探针后，`write_record` 两次都调用了它。**最小修法：**让 CLI 和脚本共用一个校验后才落盘的入口；新增断言，确保缺省或回退时原子写调用次数为零。坏记录夹具另行构造。

**P2**
- 无当前遗留项。`src/codist/impact_cone.py:27` 只列两个获准 T0 对，其他对原地覆盖已有 `@1/rev1` 会在 `src/codist/impact_cone.py:177` 被拒；`tests/test_impact_cone.py:1197` 有对应拒绝断言。
- `dispatch/M7B/T3/run/03-unittest-discover.out:631` 确有 `423 != 402`；`dispatch/M7B/T3-FIX2/report.md:50` 起逐项单列。独立计数为 **1 个入口 + 2 个子命令 + 18 个选项 = 21**，无重复。
- `dispatch/M7B/T3-FIX2/prompt.md:36` 的硬上限是 **300/200/350**。FIX2 当时的 **382/198/319** 不合格；当前实数为 **285/198/345**，已合格。`arch_impact.py` 从 HEAD 的 **1768** 行降至 **1565** 行；Git 差统计独立复核为 `113 − 316 = −203`。

**P3**
- **写集归属缺独立收据。** `dispatch/M7B/T3-FIX2/report.md:18` 声明未碰禁区；共享工作树同时显示 T0 原记录已删除、`.r2.json` 和 T2 的 `slice_digest.py` 未跟踪。`dispatch/M7B/scripts/write_impact36b.py:36` 有处置旧记录的路径，但工作树状态不能证明是谁执行，也不能据此判 T3 越界。**最小修法：**由督导附该轮开始、结束时的路径及哈希差分；T0 单独确认旧记录处置，不让 T3 回写禁区。

**其余核验**
- **旧图快照：**`src/codist/impact_cone_inputs.py:46` 按图号、修订、哈希和 `scope` 选择正文或归档，JSON 回退也要求 `scope`。在真实输入包的内存副本中标记快照缺失，`src/codist/impact_cone.py:56` 实算返回 `degraded_unknown`。
- **消费者闭包：**`src/codist/impact_points.py:254` 在迭代前并入同组件模块，`src/codist/impact_points.py:275` 在循环内追踪 `consumes`。用真实 r2 钉住的 `DRW-0001.rev30` 重算，确认 T06 消费 `plan#main`、`DRW-0001/T06` 进入二阶任务，且锥哈希与落盘值一致；记录见 `arch/impacts/PRD-0001.rev36__ARCH-0001.rev27.r2.json:318`。
- **CLI 写前校验：**`src/codist/impact_cone.py:232` 接受显式 `--milestones`；`src/codist/impact_cone.py:275` 在写入前执行记录校验和消费者共用的 `verify_content`。对真实 r2 单独调用消费者也返回 `[]`。`dispatch/M7B/T3-FIX2/report.md:85` 的退出码 **2** 属于旧记录，不是本次 r2 的结果。

本次未改文件、未改 Git、未跑全量套件。

P0=0 P1=1 P2=0 P3=1