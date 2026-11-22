rev36 **不通过**。阻断原因不是测试尚未交付，而是已注册机器块对同一输入给出了相反的放行判据。

**P1**
- **ARCH 层图变化被误判为等价。** `prd/PRD-0001.md:4850` 的 AC-180/c3 要求只改 `layers`、不改 `req_refs` 时不判 stale；需求来源 `reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md:19` 和 Rev5 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md:141` 均要求完整层图进入 ARCH 摘要。**最小修法：**将该例改为“只改层图，ARCH pin 必失效”；免重钉的正例改用跨图消费者未引用、且不改变出口的图纸内容。
- **输入快照缺失时，冲击锥可能错误放行。** `prd/PRD-0001.md:4816` 的 AC-179/c4 写“两侧均空才判 `degraded_unknown`”；来源 `reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md:10` 还要求任一输入快照缺失或不可解析时降级。另一侧有认领，不足以证明冲击锥完整。**最小修法：**在 REQ-153 和 AC-179/c4 限定“两侧均空”只适用于快照齐备且可解析时；补“一侧有认领、另一侧快照缺失或损坏”的降级用例。
- **`major` 的全局阻塞与 `complete` 的局部隔离冲突。** `prd/PRD-0001.md:1285` 的 REQ-98 要求 `major` 阻塞里程碑确认及派工；`prd/PRD-0001.md:1923` 的 REQ-155 却要求 `complete` 只冻结相交目标。对同一份 `major + complete` 记录，锥外派工会得到两个答案。来源还明确要求影响面 hold 不得阻塞里程碑确认和对齐评审（`reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md:25`）。**最小修法：**在 REQ-98/155 写明 `impact@2` 的适用边界，给 AC-181/c1 加“锥外派工、里程碑确认、对齐评审”三项判定；保留签名、评审债等独立门。
- **`align` 目标 AC 在注册时既须拒绝、又须放行。** `prd/PRD-0001.md:907` 的 REQ-64 和 `prd/PRD-0001.md:2837` 的 AC-83 要求出图时阻断不可达 AC；`prd/PRD-0001.md:4884` 的 AC-181/c3 明确豁免 `align` 认领的目标 AC。**最小修法：**给 REQ-64/AC-83 同步加窄例外：仅注册时、仅本 `align` 任务认领的目标 AC；同图其他 AC 仍阻断，收口时目标 AC 必须实跑通过。
- **AC-85 的验收命令仍断言旧行为。** `prd/PRD-0001.md:2855` 要求只改 `out_of_scope` 时只点名该条目；其绑定命令 `prd/PRD-0001.md:2858` 指向的测试，却在 `tests/test_prd_revision_impact.py:97` 断言夹具中的两个 REQ **全部**受影响。符合 rev36 的实现过不了这项验收。**最小修法：**将该测试及同文件第 148 行的夹具预期改为点名 `out_of_scope` 条目；在只改该条目的用例中断言 `req_refs` 为空。

**P2**
- **二阶闭包缺少可复核的取边规则。** `prd/PRD-0001.md:1901` 只写“二阶反向闭包”；`prd/PRD-0001.md:4816` 要求拒绝“漏答二阶”，却未规定如何发现漏算的二阶对象。实现若只遍历 `depends_on`，也可能答全自己算出的集合。**最小修法：**把来源 `reqdiscuss/codist/2026-11-21-m7b-impact-alignment.md:11` 的取边范围写进 REQ-153：`wiring`、产消关系、跨图引用与依赖、同组件模块及关联 ADR；源码调用者只作提示。给 AC-179 增加一条仅经产消关系可达的二阶对象。

**其余核对：**Markdown 机器块与注册快照 rev36 一致。相对 rev34，没有删除既有 REQ/AC；既有对象仅改 REQ-66/126/129 和 AC-85/151。五个新增 REQ 依次回指 #01–#05。五个新增 AC 均为 `cases`，共 24 个 case，组内编号连续、命令语法可解析，均注明对应任务交付后生效，未宣称已通过。

**Warning 不应全部记为存量债。** rev36 的 `prd check` 回执有 126 条 warning：117 条历史契约债、3 条既有 AC 不可达，另 6 条是本版 AC-181/c1–c6 的测试目标尚不存在（首条见 `dispatch/M7B/T0/51-prd36-check.txt:726`）。这 6 条应保留为 T4–T5 待交付提示，不并入历史基线。

CONCLUSION: fail  
P0=0 P1=5 P2=1 P3=0