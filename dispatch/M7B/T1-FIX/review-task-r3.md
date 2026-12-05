# M7B T1-FIX 只读复审（r3）

只读评审 `F:\codist`；不改文件、不写 Git、不跑全量套件。

r2 剩 3 个 P1，督导已在工作树直接修：
1. `drawing_checks.py` 的 `check_deliverable_trace` 后置过滤从 `<3` 改为 `<7`，所有非 @7 历史任务不再被 @7 追溯门拒绝；已补 `@2 + @7` 用例。
2. `plan_inputs.load_registered_arch` 不再接受外部 `events` 参数，只读 `Ledger.verified_events()`；`load_arch(root)` 同；`closure.py` 调用已去 `events=`。
3. `debt_due.parse_due` 的整数分支：非冻结身份一律 `E_DEBT_DUE_BINDS_REV`（含 0/-1），不再先报 `E_FIELD_OUT_OF_RANGE`；`tests/test_gate_decoupling.py` 与 `test_arch_v4_gates.py` 期望已同步。

请复核：
- 这 3 条是否真修复；`test_gate_decoupling`、`test_arch_v4_gates`、`test_arch_clock_shape`、`test_arch_layer_imports`、`test_arch_review` 共 82 tests 是否仍全绿（只读可跑这 5 个模块）。
- r2 的 P1-1/P1-3 父快照/账本路径是否被这次编辑回归。
- 是否有新的 P0/P1/P2；没有写 `P0=0 P1=0 P2=n P3=n`，有则 `file:line` 最小修法。
