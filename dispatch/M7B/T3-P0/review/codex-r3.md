**P0=0 P1=4 P2=2**。r2 唯一 P0 已关闭；T3 仍有 4 项 P1 未关闭。

**P0 与收据**
- 普通 `impact record --write` 和带 `--revert-of` 的旧 CLI 都走 `src/codist/impact.py:607`。`src/codist/arch_impact.py:209` 在写文件前按账本判定适用新对，不再给 `revert_of` 例外；存在修改或删除的 REQ/AC 时，两条路径都不能落盘 `@1`。
- 里程碑确认、图纸注册、派工、里程碑收口共用同一判据：适用新对缺记录或只有 `@1`，四点位均在授权放行前返回 `E_IMPACT_HOLD`，有效 grant 也不能绕过。见 `src/codist/arch_impact.py:955`、`src/codist/arch_impact.py:1402`。历史 `@1` 仍可读，见 `src/codist/arch_impact.py:167`。
- `tests.test_impact_cone` 已有收据为 **7/7 OK，退出码 0**：`dispatch/M7B/T3-P0/run/01-test-impact-cone.out:25`。这 7 项未单独调用 `--revert-of`；该分支的关闭结论来自本轮源码复核，不是新增测试结果。本轮未改文件、未写 Git、未跑测试。

**剩余 P1（r1 原编号）**
- **P1-1** · `src/codist/impact_points.py:75`、`src/codist/impact_cone_inputs.py:116`：`ledger_seq` 可省略，省略后回退到当前对注册时，漏掉注册后、写记录前的图。最小修法：新 `@2` 必填写入时的账本序号，复算不得回退。
- **P1-2** · `src/codist/impact_cone_inputs.py:66`：旧正文不可用时，不含 `scope` 的注册 JSON 仍被当成完整输入，仅存在于旧 `scope` 的认领会漏掉。最小修法：按版本和哈希读取含 `scope` 的快照；取不到就标为 `degraded_unknown`，不得判 `complete`。
- **P1-3** · `src/codist/impact_points.py:290`：同组件模块在闭包返回时才并入，其消费者不再被追踪。最小修法：把这些模块放入同一轮迭代，直到模块、图纸、任务集合均不再增长；用 `plan#main` → `DRW-0001/T06` 验证。
- **P1-5** · `src/codist/impact_cone.py:325`、`src/codist/impact_cone.py:333`：`record --write` 固定写空里程碑，有 ARCH `flags` 时无法生成合规记录；写前也没执行消费者的 `verify_content`。最小修法：允许显式填写受影响里程碑，落盘前复用消费端的记录与证据校验。

**剩余 P2（r1 原编号）**
- **P2-1** · `src/codist/impact_cone.py:242`、`src/codist/impact_cone.py:267`：任意对的 `@1/revision=1` 仍可被 `@2` 原地覆盖，例外未限定于获准的 T0 对。
- **P2-3** · `dispatch/M7B/T3/run/03-unittest-discover.out:631`、`dispatch/M7B/T3/draft-report.md:8`：全量旧收据有 `423 != 402`；草稿仍未单列 T3 新增 21 个 CLI 能力造成的计数差异。

**已关闭、不计数：** P1-4（`@2` 证据复核使用钉住的图纸索引）；P2-2（测试从账本事件独立构造期望图纸集）。