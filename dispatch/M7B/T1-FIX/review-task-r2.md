# M7B T1-FIX 只读复审（r2）

你是只读评审者。仓库 `F:\codist`。**不要修改文件、不要写 Git、不要跑全量套件**（会与 T2 抢锁）。只复核 T1 r1 的 5 P1 / 3 P2 是否真修复，并确认没有把 T2 文件算进 T1。

## 输入

- 原始缺陷：`dispatch/M7B/T1/review/codex-r1.md`
- T1-FIX 报告：`dispatch/M7B/T1-FIX/fix-report.md`
- 证据：`dispatch/M7B/T1-FIX/run/01..06-*.out`
- 当前 diff：`git diff -- src/codist tests/test_gate_decoupling.py tests/test_arch_clock_shape.py tests/test_arch_layer_imports.py tests/test_arch_review.py`，新文件 `src/codist/debt_due.py`
- 当前 T2 改动（`slice_digest.py` / `prd_revision.py` / `review_checks.py` / `arch_evidence.py` / `drawing_arch_pin.py`）**不属于 T1 r2**；不要把它们算成 T1 缺陷，但要检查 T1 是否误改了它们。

## 必核

1. P1-1 父快照 schema：`prior_revision` 是否从 hash 匹配的父正文取 `codist/drawing@<n>`；`declarations` 对父 schema 缺失/不符是否 `E_LEGACY_TASK_MODIFIED`；只读探针不产新 revision。
2. P1-2 旧任务 `check_deliverable_trace`：是否按 `task_versions` 只对 `>=7` 任务跑；`@2` 历史任务 + 新增 @7 同图用例是否真覆盖。
3. P1-3 `plan_inputs.load_arch`/`closure`：是否只认已验证账本最新 `arch.registered` + 快照 hash；草稿 rev26 vs 账本 rev25/篡改/缺失是否阻断。
4. P1-4 整数 `due`：是否不再用 `current_rev<26` 猜；`FROZEN_LEGACY_DUES` 空集下新增整数一律 `E_DEBT_DUE_BINDS_REV`；三表与收口同判据；旧测试夹具是否同步。
5. P2-1 ratchet 行 `path` 覆盖、`due:null`；P2-2 旧图 CLI 接缝；P2-3 固定迁移前码集。
6. 行数余量：15 个生产文件；`debt_due` ≤200，`drawing_codes`/`arch_layers`/`drawing_schema`/`drawing_checks`/`drawing_registry` 净增 ≤0，`arch_register` ≤493，`declarations` ≤400。
7. 全量 64 条失败归因是否诚实：57 条 T0 未注册 + 既有红测、5 条 T2 并行、2 条 `test_arch_v4_gates` 已由督导改夹具（现应 402/dual-anchor）；不得把 T1 自身错误混进 T0/T2。
8. 只写 `P0=0 P1=0...` 或逐条 `file:line` 最小修法；不要建议重构。
