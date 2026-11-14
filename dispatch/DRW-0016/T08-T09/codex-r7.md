**暂不能收口：P0=0 P1=1 P2=0。** 本轮仅只读审查、复算收据哈希，未运行测试套件、未修改文件。

r6 逐条核验：

| r6 项 | r7 结论 |
|---|---|
| P1 里程碑正文修改后重绑哈希自证 | **部分修复，仍未关闭。** 计数对账已实现，真实数据为 10/10、139/139；新增测试覆盖数量变化，但未解决等量修改正文。 |
| P2 scope 显式 `null` 被当空范围 | **已修复。** [review_checks.py:64](/F:/codist/src/codist/review_checks.py:64) 区分缺字段与 `null`；[test_m6_review.py:1603](/F:/codist/tests/test_m6_review.py:1603) 对四个字段分别断言拒绝码与路径。 |

**P1：里程碑正文保持计数不变时，仍可通过重绑哈希自证。**

位置：[review_store.py:679](/F:/codist/src/codist/review_store.py:679)、[review_store.py:708](/F:/codist/src/codist/review_store.py:708)。

例如，只修改某个里程碑的 `after`、`to_state`，或把一条 `requirement_milestone` 分配改到另一个里程碑，保持 PRD/ARCH pin 和两个计数不变，再更新报告的 `sha256/bytes_len`。当前检查仍会通过，最终返回的是**修改后文件自身**的 canonical hash，没有与确认时的正文摘要比较。

[test_m6_review.py:1733](/F:/codist/tests/test_m6_review.py:1733) 的负例仅将里程碑数量从 0 改为 1，因此不能证明上述路径被拒。

判据：REQ-129 / AC-154，以及本轮要求的“被评制品内容从注册事实复核、修改后重绑仍拒”。

修法：**需要先写 `dispatch/DRW-0016/T08-T09/propose.md`（schema 变更）再停。** 提案应建立与确认 revision 绑定的不可变计划正文摘要，并补充“计数不变、正文变化、重绑哈希仍 stale”的断言。现有账本确实没有该摘要，此项属于合同变更阻塞，**不计为本轮允许直接改代码的修复**；仅登记为 T10+ 边界不足以关闭当前 P1。

五个面的独立复查：

1. **三轴：0。** 声明只参与比较；无上一版声明 delta 被拒。六档推导、无 `task.*` 收口、重开和再收口有对应逻辑；注册表/账本读取失败、坏条目、非法 revision、注册表为目录均拒。投影落后时纳入账本事实。
2. **`@2` / `@1`：0。** 上限、拒绝时不截断、反序排序、逐字节复现均有实际断言；`@1` 可读，但被校验及放行依据入口拒绝。
3. **输入绑定：上述 P1，其余 0。** stale 为 block；核字节、上游完整 pin 集合及材料哈希。删 pin、错误 rubric、逻辑名材料、孤立快照、坏 pin、图纸改快照重绑及畸形 scope 均有拒绝路径；coverage 按传入 scope 逐项核。
4. **探针：0。** 均先真实调用再无条件 fail；源码、图纸与最终输出中的消息逐字一致。
5. **既有测试：0。** 相对 HEAD，`ReviewEntry` 方法体未改，未删测试、放宽断言或加 skip。T02 `_report_channel` 仍解析第一段 JSON 围栏。

额外检查：新增拒绝码 **0**、新增子命令 **0**、判定路径墙钟调用 **0**；`at=unspecified` 不能作为放行时点；`run` 写报告前仍调用 `validate_report`。新增函数测试有返回值、拒绝码、路径及空字节/未截断断言；CLI 退出码与写入副作用由保留的 `ReviewEntry` 覆盖；临时夹具使用 `tempfile` 与 `addCleanup`。

最终 **17 份 `k` 输出的 SHA-256 全部匹配日志**：T08 `01k…05k`、T09 `01k…03k`、公共 `90k…98k`；两条探针退出 **1**，其余 **0**。[90k:76](/F:/codist/dispatch/DRW-0016/T08-T09/run/90k-unittest-all.out:76) 为 **2789 tests / OK**，`98k` 为 **28 tests / OK**。当前尚无最终 `report.md`，不能核对其数字；后续报告应引用 2789。

**P0=0 P1=1 P2=0**