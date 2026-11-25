root agent idle; waiting up to 2h0m0s for 1 background task(s)
I have implemented both P1 fixes in [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) and added the counterexample tests in [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py). Waiting for the verification run (line count, `test_supervisor_wake` + `test_supervisor_loop`, and `codist.arch check`) to complete.
Running the four verification commands to capture `run/35..38-*.out` and append their tool-generated records to [gates.log](file:///F:/codist/dispatch/DRW-0025/T05/run/gates.log). Waiting for completion.
已完成裁定 R5（DRW-0025/T05）的两项 P1 精确修复与验收；未扩大改动面、未写 Git、未发起自评审。

### 修复摘要

- **P1-1（red 证据校验 `.out` 顶部 `actual_exit` 且拒收 0）**：
  - [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L51-L97) 新增 `_out_actual_exit` 解析 `.out` 顶部（空行前）唯一 `actual_exit:` 退出码；`_verify_red_evidence` 核验 `.out` 的 `actual_exit` 与 `report.md`、`gates.log`、worker receipt 及非零 `expect_exit` 一致，且 `actual_exit == 0` 或缺失/重复一律拒收并唤醒 `red_evidence_missing`。`_parse_red_records` 同时回查 `report.md` 引用文件在 `gates.log` 中的退出码记录。
  - [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L95-L129) 与 [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L325-L336) 补齐 `.out` 写 `actual_exit: 0`、全记录写 0、`.out` 与记录退出码矛盾（`2` vs `1`）、缺 `actual_exit` 四类负例。
- **P1-2（`proposal.*` 回查 `proposal.raised`、`grant.issued` 按 `task` 判归属）**：
  - [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L27-L50) 与 [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py#L353-L361) 将完整已验账本 `current` 传入 `_is_drift`：`proposal.decided` 等用 `proposal_id` 回查账本内 `proposal.raised` 的 `drawing_id`/`task_id`（无对应或无归属时 fail-closed），命中本任务暂停、其他任务放行；`grant.issued` 按自带 `task`（及短任务 ID 的 `scope.drawings`）判归属，其他任务放行、本任务暂停（`grant.revoked` 同步按 `grant_id` 回查 `grant.issued`）。
  - [test_supervisor_wake.py](file:///F:/codist/tests/test_supervisor_wake.py#L357-L429) 补齐本任务合法 `proposal.decided` / `grant.issued` 暂停与其他任务 `grant.issued` / `proposal.decided` 放行用例。
- [supervisor_wake.py](file:///F:/codist/src/codist/supervisor_wake.py) 总行数维持 **399 行**（≤400 行上限）。

### 验收与证据

四份证据已落盘并由工具追加至 [gates.log](file:///F:/codist/dispatch/DRW-0025/T05/run/gates.log)（前缀 `t05-r5`），[report.md](file:///F:/codist/dispatch/DRW-0025/T05/report.md) 已追加「评审 R3 处置」：

| 项 | 证据文件 | 退出 | 结果 / SHA-256 |
|---|---|---:|---|
| P1-1 red `actual_exit` 与负例 | [35-red-actual-exit.out](file:///F:/codist/dispatch/DRW-0025/T05/run/35-red-actual-exit.out) | 0 | 3 项通过 (`9f9d8b3c…`) |
| P1-2 `proposal.decided` / `grant.issued` 归属 | [36-drift-proposal-grant.out](file:///F:/codist/dispatch/DRW-0025/T05/run/36-drift-proposal-grant.out) | 0 | 3 项通过 (`d7adb59a…`) |
| 验收命令 1：`test_supervisor_wake` + `test_supervisor_loop` | [37-targeted.out](file:///F:/codist/dispatch/DRW-0025/T05/run/37-targeted.out) | 0 | 33 项通过 (`79477463…`) |
| 验收命令 2：`codist.arch check arch/ARCH-0001.md` | [38-arch-check.out](file:///F:/codist/dispatch/DRW-0025/T05/run/38-arch-check.out) | 0 | 仅留既有预算未校准告警 (`2862fc42…`) |
