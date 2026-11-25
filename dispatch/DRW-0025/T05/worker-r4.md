root agent idle; waiting up to 2h0m0s for 1 background task(s)
I've implemented the three fixes in [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) and added the new regression tests in [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py). Waiting for the test run to finish, after which I will compact [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) back within its 400-line ARCH ceiling and re-verify.
[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) is now 397 lines and passes `codist.arch check arch/ARCH-0001.md`. I am running the targeted tests, full `test_supervisor_wake` + `test_supervisor_loop` suite, and `arch check` to capture `run/31..34-*.out` and append to `gates.log`.
已完成裁定 R4（T05）的 2×P1 + 1×P2 修复与验证；未发起自评审，待督导侧复审。

### 修复摘要

- **P1-1（红步骤不复跑，改为核验历史失败证据）**：[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) 中 `_advance` 仅复跑 green 步骤（`expect_exit == 0` 且非 `intent == "red"`）；red 步骤调用 `_verify_red_evidence` 核验 `dispatch/<target>/run/*.out` 存在、SHA-256 与 `report.md`/`gates.log`（及 worker receipt）一致、退出码匹配非零期望，且 mtime 早于本任务实现落盘时间。缺证据、哈希不一致或时间晚于实现时唤醒 `red_evidence_missing`，不推进任务。
- **P1-2（账本漂移按任务相关事实判定）**：[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) 新增 `_is_drift` 与 `_verify_no_drift`——允许 `note.recorded`（任意 `affects_current`）、`note.closed`、`arch.registered`、`review.*` 与其他任务事件；拒绝本任务 `task.*`、本 `dispatch_id`/本任务 `dispatch.*`、本任务 `proposal.*`、活动图纸 pin 变化，并在提交前锁内复核信封/收据/报告字节哈希。
- **P2-1（连续静默阈值持久化）**：[supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) 将连续静默计数原子持久化到 `run/supervisor/stall.json`（`codist/supervisor-stall@1`），按目标任务读回，正常完结归零；暂停退出并新建 `WakeService` 恢复后接着计数。文件行数保持 **397 行**（≤400 行上限）。

### 测试与验收证据

在 [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py) 补齐定向回归，四份证据已落盘并由工具追加至 [gates.log](file:///F:/codist/dispatch/DRW-0025/T05/run/gates.log)，[report.md](file:///F:/codist/dispatch/DRW-0025/T05/report.md) 已追加「评审 R2 处置」：

| 项 | 证据文件 | 退出 | 结果 / SHA-256 |
|---|---|---:|---|
| P1-1 红绿同命令 / 缺证据 / 绿失败 | [31-red-green.out](file:///F:/codist/dispatch/DRW-0025/T05/run/31-red-green.out) | 0 | 3 项通过 (`ab4f8676…`) |
| P1-2 验收期漂移 & P2-1 跨重启静默 | [32-drift-stall.out](file:///F:/codist/dispatch/DRW-0025/T05/run/32-drift-stall.out) | 0 | 3 项通过 (`5a7dc193…`) |
| 验收命令 1：`test_supervisor_wake` + `test_supervisor_loop` | [33-targeted.out](file:///F:/codist/dispatch/DRW-0025/T05/run/33-targeted.out) | 0 | 32 项通过 (`2f3e5d15…`) |
| 验收命令 2：`codist.arch check arch/ARCH-0001.md` | [34-arch-check.out](file:///F:/codist/dispatch/DRW-0025/T05/run/34-arch-check.out) | 0 | 仅既有预算未校准告警 (`b73a4fb7…`) |
