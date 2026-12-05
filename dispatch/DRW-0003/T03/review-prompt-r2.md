# 独立只读评审（第二轮）：DRW-0003 / T03 的 fix-only

你是独立评审者，只读。仓库根：`F:\codist`。第一轮你判 2 P1 + 1 P2，不能收。

本轮修复：
1. **幂等前提**：`codes.md` §3.2(a)/§3.6 与 `T03/receipt.md` 已改成“先判据、后事件”：有缺口先退 2，
   判据全绿且已有事件才按 `milestone_id` 幂等退 0；已收口后证据失败仍退 2。
2. **拒绝带 fix**：`closure._print_fix(code, detail)` 按上下文给对症 fix——plan/PRD 的
   `E_BLOCK_MISSING`/`E_BLOCK_NOT_JSON`/`E_TYPE_MISMATCH`、账本码（查 `ledger_codes.LEDGER_CODES`）、
   `E_USAGE`、`E_LEDGER_BUSY` 都打印 fix 行。
3. **坏 plan 守卫**：`_scope` 对 `milestones` 非数组抛 `E_TYPE_MISMATCH`，不再 `TypeError`/traceback；
   新增 `test_bad_plan_milestones_type_is_an_input_error`。
4. **规模**：`DRW-0003` 升 rev7（seq 79），例外 `closure.py:585`、`closure_model.py:418`。

请核对：
- 两份文档的幂等表述是否与 `confirm` 的实际顺序一致；
- plan 缺失/坏、账本码、`E_USAGE` 的拒绝是否真的“码 + fix”，有没有新增未登记码；
- 坏 plan 的路径是否已是 `E_TYPE_MISMATCH`、有测试；
- rev7 行数与例外是否一致，除例外/revision/hash 外有没有改合同；
- 有没有新 P0/P1。

输出 P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
