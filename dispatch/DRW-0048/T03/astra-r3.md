P0: 0  
P1: 1  
P2: 0

## 四问裁定
1. **通过。** `src/codist/worker.py:241` 直接调用档四的 `guard_dispatch`，没有另写阻塞判据。`@2/BLOCK_NO_ROUTE → task.activated` 不清除活动阻塞；`tests/test_m10_redispatch.py:208` 覆盖这条序列，拒派断言同时检查零探测、零执行、零进程、零新增事件。在这条序列后追加合法的 `task.unblocked(to=current)`，守卫会清除阻塞，已有激活仍满足重派授权；这是静态路径结论，该用例本身只测到拒派。
2. **通过。** `src/codist/ledger_shapes.py:440` 对所有 `task.blocked` 按版本检查：无版本取 `@1`，八码中只有七个可用于任务。无版本的 loop-only 码在追加前以 `E_FIELD_OUT_OF_RANGE` 拒绝，零新增事件。写入与档四计入共用该函数；合法旧记录回放不补写版本字段。
3. **写入端通过。** `src/codist/ledger_store.py:325` 在加锁、轮转和追加之前传入真实的 `obj["kind"]`。`tests/test_m10_redispatch.py:232` 对同一份第九码 payload 同时断言：`system` 封套拒绝且账本不变，`task` 封套恰好新增一条并被档四计入。
4. **发现一处验链缺口。** 未见既有 `E_SEGMENT_TAMPERED` 断言漂移，也未见 `worker_contract` 的其他语义变化；但 `ledger_core` 验链与 `supervisor_converge` 对错误封套的处理不一致。候选 10 项哈希绑定均已核对；本轮未跑测试、未改文件、未写 Git。

## Findings
- [P1] `src/codist/ledger_core.py:967` — `verify_chain` 已取得真实封套，却调用 `validate_payload(..., for_write=False)` 而不传 `object_kind`，因此按默认 `"task"` 校验。r2 写入端能留下的 `system` 封套 + `@2/BLOCK_NO_ROUTE` 记录，只要哈希链完整，仍会由 `verified_events()` 交付为已验证事件；档四却在 `src/codist/supervisor_converge.py:210` 按真实 kind 将其排除。应在验链时传入 `obj["kind"]`，并用这条哈希完整的错封套记录断言读取端报 `E_SEGMENT_TAMPERED`，而不是静默交付。

## 结论
fail