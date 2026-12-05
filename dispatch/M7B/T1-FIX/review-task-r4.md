# M7B T1-FIX 只读复审（r4）

只读复核 `F:\codist`；不改文件、不写 Git、不跑全量套件。

r3 的 1 条 P1 已修：`drawing_checks.py` 仅在顶层 `version >= 7` 时过滤 `<7` 历史任务；顶层 `@3`–`@6` 保留全部追溯 finding。`test_gate_decoupling`、`test_arch_v4_gates`、`test_arch_clock_shape`、`test_arch_layer_imports`、`test_arch_review` 共 82 tests OK（2 skipped）。

请复核该修复是否成立、是否引入新 P0/P1/P2；无则写 `P0=0 P1=0 P2=n P3=n`，有则 `file:line` 最小修法。不要重开 T2 项。
