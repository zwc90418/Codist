# M7B T3 草稿报告（评审前）：钉死输入的冲击锥

- **状态**：`STATUS: draft`。代码、5 个定向测试与 151 项回归已落盘；T0 未注册导致真实仓 `impact_cone check` 无法通过；未写 `report.md`、未 Git、未调用 codex。
- **代码**：`src/codist/impact_points.py`、`impact_cone_inputs.py`、`impact_cone.py`（新建）；`arch_impact.py`（净增 0）；`arch/impacts/PRD-0001.rev35__ARCH-0001.rev26.json`（`@1→@2`）；`tests/test_impact_cone.py`。
- **证据**：
  - `dispatch/M7B/T3/run/01-test-impact-cone.out`：5 tests OK，exit 0。
  - `dispatch/M7B/T3/run/02-targeted-suite.out`：151 tests OK（含 `test_arch_impact_diff`/`impact_prd_readonly`/`impact_matrix`/`layers`），exit 0。
  - `dispatch/M7B/T3/run/03-unittest-discover.out`：3410 tests，52 failures + 19 errors（T0 未注册的前置失败占主导；另含 T1/T2 既有树污染），exit 1。
  - `dispatch/M7B/T3/run/04-arch-check.out`：exit 2，仅 `E_ARCH_PRD_MISMATCH`。
  - `dispatch/M7B/T3/run/05-cone-check-repo.out`：exit 2，`E_IMPACT_CONE_MISMATCH`：rev35/26 在账本无注册事件（T0 未注册，非 T3 伪造）。
- **未决**：T0 注册后需重跑 `impact_cone check --pair PRD-0001.rev35__ARCH-0001.rev26`；T0 的 `@2` 记录真实证据需随注册补齐；T1/T2 树污染全量归因待最终树。
