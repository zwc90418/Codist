# M7B T2 草稿报告（评审前）：切片摘要与历史回填

- **状态**：`STATUS: draft`。代码与定向测试已落盘；T0 仍未注册，全量含 T0 前置失败；未写 `report.md`、未写 Git、未调用 codex。
- **代码**：`src/codist/slice_digest.py`（新建，350 行）、`prd_revision.py`（净减 99）、`review_checks.py`（净减 4）、`arch_evidence.py`（+90）、`drawing_arch_pin.py`（-2）；测试 `tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/`。
- **证据**：
  - `dispatch/M7B/T2-FINISH/run/01-test-slice-digest.out`：5 tests OK，exit 0。
  - `dispatch/M7B/T2-FINISH/run/02-targeted-suite.out`：189 tests，2 failures（均为 T0 草稿 `DRW-0022` 未入 `REVIEW-DEBT` 的 `E_REVIEW_DEBT_COVERAGE`），exit 1。
  - `dispatch/M7B/T2-FINISH/run/03-unittest-discover.out`：3404 tests，93 failures + 19 errors（大部分为 T0 未注册/注册前草稿与 T1 测试树污染；需按最终树复跑归因），exit 1。
  - `dispatch/M7B/T2-FINISH/run/04-arch-check.out`：exit 2，仅 `E_ARCH_PRD_MISMATCH`（PRD rev35 未注册）。
  - `dispatch/M7B/T2-FINISH/run/05-extra-and-lines.out`：67 tests OK；行数：slice_digest 350/350、prd_revision -99、review_checks -4、arch_evidence +90、drawing_arch_pin -2。
- **未决**：T0 注册（PRD35/ARCH26/plan/DRW-0022）未完成，导致真实仓 `arch check`/全量前置失败；T2 未自行改 PRD/ARCH 绕过。`test_slice_digest` 的 c3 已修（不再调用不存在的 `_load_pinned_prd`）。
