VERDICT: fail  
COUNTS: P0=0 P1=1 P2=3 P3=0 advisory=0

**F01–F06 核销**

| R1 项 | 状态 | Round 2 核查结果 |
|---|---|---|
| F01 段尾截断 | 原例已修，新增边界未通过 | `tests/test_ledger_query.py:479` 对完整末行被删的情况检查两个入口：退出 2、stdout 为空、错误码正确。缺 HEAD 的只读重建也有断言。现有比较仍有一处漏报、一处误报，见 F07、F08。 |
| F02 申请与裁定 | 部分核销 | 裸 `task_id` 的裁定已按 `proposal_id` 继承。双任务夹具证明查 T01 不混入 T02，但完整任务引用仍会漏查，见 F09。 |
| F03 冲突坐标 | 部分核销 | `task.completed` 原例已修：两张图和裸任务查询均排除冲突事件，无过滤历史保留事件但不输出 `task`。申请分支还有一条绕过校验的路径，见 F03。 |
| F04 归档路径 | 已核销 | `src/codist/ledger_query.py:286` 提取两种生产者路径；`tests/test_ledger_query.py:265` 分别核对单事件和顶层汇总，正文打开拦截仍在。 |
| F05 缺 `actor.id` | 已核销 | `src/codist/ledger_query.py:309` 仅在源事件含 `id` 时输出；两个入口的字节一致性及仅含 `role` 的摘要均有断言。 |
| F06 超长数值 | 已核销 | `src/codist/ledger_query.py:98` 先判全零，再捕获整数转换超限；`--since-seq` 与对象修订号共用该路径，均有 5,000 位零值和正数用例。 |

**三透镜**
- **biz：不通过。** 归档引用和角色摘要已符合契约，但申请历史仍存在漏查和错误归属。
- **break：不通过。** 最新收据中 C-02 至 C-05 均为 `OK`；这些断言未覆盖下列 HEAD 时序与坐标分支。本轮只读源码和收据，未改文件，未运行测试或门禁。
- **arch：行数与只读边界通过。** `ledger_query.py` **381** 行、`ledger_view.py` **384** 行（相对图纸基线净减 **16**）、`ledger.py` **143** 行，均未超限。未将已知施工期状态或 T02/T03 范围计入缺陷。

**Findings**
- **F07 · P1｜HEAD 落后时，已记录的哈希冲突被放行。** `src/codist/ledger_query.py:77` 只在链尾与 HEAD **同序号**时比较哈希。若有效 HEAD 记录第 N 条，而内部校验通过的链已有 N+1 条，即使链中第 N 条与 HEAD 的哈希不同，两个入口仍会输出摘要。HEAD 落后本身不是损坏，但同一序号上的哈希冲突不能忽略。应对照 HEAD **所指事件**，而不只对照末条。契约：`drawings/DRW-0026.md:285`（W-02）。
- **F08 · P2｜正常追加可被误报为篡改。** `src/codist/ledger_query.py:73` 先读完整事件流，再读 HEAD。读者取得第 N 条后，若写者完成正常追加并更新 HEAD（`src/codist/ledger_store.py:345`），读者就会拿旧链尾与新 HEAD 比较并退出 2。该加载器也供 L1/L2 使用。应以扫描前取得的 HEAD 为校验基准，或在判损前只读复核快照是否稳定；不应通过写锁或重建 HEAD 修复。契约：`drawings/DRW-0026.md:379`（正常 L3 查询）、`drawings/DRW-0026.md:412`（L1/L2 不退化）。
- **F09 · P2｜完整任务引用使申请及裁定都查不到。** 现有消费者明确接受 `task_id` 为裸 ID 或完整引用（`src/codist/worker_receipt.py:84`）。对 proposal 对象，若 `drawing_id=DRW-0001`、`task_id=DRW-0001/T01`，`src/codist/ledger_query.py:242` 把完整引用直接存入任务分量，裁定再继承该值。结果无论查 `T01` 还是 `DRW-0001/T01` 都不命中。应先拆分完整引用并核对图纸，再登记申请坐标。契约：`drawings/DRW-0026.md:379`（T01 `expect`、AC-195/c1 精准命中）。
- **F03 · P2｜申请省略 `task_id` 时，冲突图纸仍被认作确定归属。** `proposal.raised` 的 `task_id` 可省略（`src/codist/ledger_shapes.py:237`）。若对象为 `DRW-0001/T01`、负载只指定 `drawing_id=DRW-0002`，`src/codist/ledger_query.py:245` 直接拆对象 ID，忽略负载图纸；申请及后续裁定都会误入 T01 查询。应保留无过滤历史，但不给冲突申请及其裁定派生 `task`。契约：`drawings/DRW-0026.md:379`（T01 `expect`、AC-195/c1 精准命中）。

**Advisory**  
None。R1 的 A01 已核销：`tests/test_ledger_query.py:210` 默认使用 `NOW`，并在进程内 CLI 调用期间替换 `clock.utc_now`。