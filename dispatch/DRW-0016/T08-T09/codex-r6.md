**暂不能收口：P0=0 P1=1 P2=1。** 本轮仅只读审查、重算既有收据哈希；未运行测试套件，未修改文件。

r5 四项逐条核对：

| r5 项 | r6 结果 |
|---|---|
| 合法里程碑报告必判 stale | 成功分支与 `ok=True` 断言已补，但未证明正文是已确认内容，见① |
| 收口后重开降成未开工 | 已修复；保留开工事实，再收口恢复完工，低档声明被拒 |
| ARCH 注册表为目录静默通过 | 已修复；明确抛 `StoreError`，目录负例检查拒绝码 |
| 畸形 scope 项被删除 | `[None]` 已拒；字段直接为 `null` 仍被吞掉，见② |

**P0：0。**

**① P1：里程碑正文仍可通过“修改＋重绑哈希”自证。**

位置：[review_store.py:653](/F:/codist/src/codist/review_store.py:653)、[review_store.py:676](/F:/codist/src/codist/review_store.py:676)、[review_checks.py:225](/F:/codist/src/codist/review_checks.py:225)。

`_milestone_content_hash` 只对齐确认事件的 PRD/ARCH pin，随后直接返回**当前文件**的 canonical hash，没有与独立保存的已确认正文摘要比较；调用者也仅检查是否抛异常。因此，保持 pin 不变，修改 `milestones` 或需求分配，再更新报告的 `sha256/bytes_len`，仍能通过绑定。

新增成功夹具甚至让事件声明 `milestone_count=1`，正文却为 `milestones=[]`，仍断言成功（[test_m6_review.py:1686](/F:/codist/tests/test_m6_review.py:1686)）。目前没有计划正文篡改后重绑仍拒的配对断言。

判据：REQ-129 / AC-154，及 r5 明确要求“不能跳过内容复核”。  
修法：确认时保存与 revision 关联的不可变正文摘要或快照，绑定时复核；补合法成功、保持 pin 不变但修改正文后重绑仍返回 `E_REVIEW_RECORD_STALE` 的配对用例。

**② P2：scope 字段显式为 `null` 时仍被解释为空范围。**

位置：[review_checks.py:64](/F:/codist/src/codist/review_checks.py:64)。

`scope.get(field)` 得到 `None` 后直接置 `[]` 并继续。合法任务范围混入 `"ac_refs": null`，不会产生类型错误；只要其它范围已覆盖，仍可返回 `ok=True`。本轮只覆盖了数组内部含 `None` 的情况。

判据：REQ-129 的逐项覆盖及本轮“四个面为字符串数组”的要求。  
修法：区分缺字段与显式 `null`；对 `null` 返回 `E_TYPE_MISMATCH: /scope/<field>`，并补四个字段的负例。

五个必答面：

1. **三轴：0。** 声明只用于比较；无上一版 delta 会拒。六档、无 task 收口、重开及再收口有对应逻辑；注册表/账本读取异常和非法注册 revision 会拒，投影落后时合并账本事实。
2. **`@2`：0。** 条数、字节、brief 上限及不截断有断言；排序、反序输入、逐字节复现有断言。`@1` 可读，但验证与放行检查均拒绝。
3. **输入绑定：未通过，见①②。** stale 保持 block；其它字节绑定、完整 pin（含 `architecture.arch`）、删 pin、逻辑名材料、错 rubric、孤立快照、坏 pin、图纸篡改重绑及 coverage 缺项检查已具备。
4. **探针：0。** 均先调用真实入口，再无条件 `self.fail`；消息与图纸及最终输出逐字一致。
5. **既有测试：0。** 相对 HEAD，`ReviewEntry` 方法未改；未删测试、放宽断言或加 skip。T02 的 `_report_channel` 仍解析第一段 JSON 围栏。

额外检查：新增拒绝码 **0**，新增子命令 **0**，所审判定路径墙钟调用 **0**。`at=unspecified` 被放行检查拒绝；`run` 写报告前仍调用 `validate_report`。新增回归有结果、拒绝码和字节断言，临时夹具使用 `tempfile`＋`addCleanup`，探针使用上下文清理；既有退出码及副作用断言保留。

最终 **17 条 `j` 收据 SHA-256 全部匹配**：T08 `01j…05j`、T09 `01j…03j`、联合 `90j…98j` 齐全；两条探针退出 **1**，其余 **0**。[90j 输出](/F:/codist/dispatch/DRW-0016/T08-T09/run/90j-unittest-all.out:76) 为 **2789 tests / OK**，`98j` 为 **28 tests / OK**。两份 `report.md` 尚未生成，不能核对未来报告数字；当前可引用的全量数字是 **2789**。

**P0=0 P1=1 P2=1**