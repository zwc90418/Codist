root agent idle; waiting up to 2h0m0s for 1 background task(s)
正在等待 T01 验收命令与定向回归测试完成。
已完成 T01 全部验收命令（`run/12-verify-*.out` 逐条 `exit=0`）与定向回归测试（`run/13-targeted.out`，67 tests OK）。正在等待独立性自评审 `codex-r7` 完成。
**结论**：T01 收口轮的验收命令与定向回归均全绿，但独立只读评审 [codex-r7.json](file:///F:/codist/dispatch/DRW-0025/T01/codex-r7.json) 给出 `verdict=fail`（`P0=0 / P1=0 / P2=2`）。按「本轮禁改 `src/**`、`tests/**`、`docs/**`（第 4 条仅放开 P0/P1 且不含 `docs/**`）」与「worker 不自裁 / 不自挂或自豁免 P2」，已停手更新 [blocked.md](file:///F:/codist/dispatch/DRW-0025/T01/blocked.md)（`STATUS: blocked`，`PROPOSE: fix-only`），**未创建 `report.md`**，未改任何代码/文档/Git/账本。

### 阻塞原因（`codex-r7` 两条已核实 P2）

| # | 严重度 | 位置 | 问题摘要 |
|---|---|---|---|
| 1 | P2 | [supervisor.py](file:///F:/codist/src/codist/supervisor.py#L27) | `_Parser` 未设 `allow_abbrev=False`，`run --he` / `check-config --he` 被 argparse 匹配成 `--help` 退 0，绕过 W-01 的 `E_FIELD_OUT_OF_RANGE`（退 2）拒绝契约。 |
| 2 | P2 | [codes.py](file:///F:/codist/src/codist/codes.py#L266)、[DRAWING-CODES.md](file:///F:/codist/docs/DRAWING-CODES.md#L619) | `E_SUPERVISOR_BUDGET_ACTION` 的 `fix` 写成「kill 不得绕过失联宽限与 timeout_s 兜底」，与 [DRW-0025.md](file:///F:/codist/drawings/DRW-0025.md#L1731) 要求人工 `--action kill` 即刻回收进程树相反（宽限 + `timeout_s` 仅约束无人响应自动回收）。 |

### 本轮已落盘产物

| 产物 | 结果 | sha256 |
|---|---|---|
| [12-verify-2-c02-roundtrip.out](file:///F:/codist/dispatch/DRW-0025/T01/run/12-verify-2-c02-roundtrip.out) | `exit=0`（C-02） | `c88cb69492df07a61086dfb8b22435678d32f043a2ad6ee4d0ceb7596f8ffdd6` |
| [12-verify-3-c03-invalid-rejected.out](file:///F:/codist/dispatch/DRW-0025/T01/run/12-verify-3-c03-invalid-rejected.out) | `exit=0`（C-03） | `2dfeaf3fea2e18e247e1118cb5f2731c2b1e39d29f054172ee4ac36e29c4187c` |
| [12-verify-4-c04-check-config.out](file:///F:/codist/dispatch/DRW-0025/T01/run/12-verify-4-c04-check-config.out) | `exit=0`（C-04） | `355dfe583e5380ff745a5df31f5c61ff2a6f0d78ccaf3cb67ebfce0634df74c5` |
| [12-verify-5-c05-unknown-subcommand.out](file:///F:/codist/dispatch/DRW-0025/T01/run/12-verify-5-c05-unknown-subcommand.out) | `exit=0`（C-05） | `003b5f9c03bdbe702e749bf4e94bb8d8c75c874f30a150c9c399fcdceca1afb2` |
| [13-targeted.out](file:///F:/codist/dispatch/DRW-0025/T01/run/13-targeted.out) | `exit=0`（67 tests OK） | `9ec2d83f6a163ff6811ea74b7f75b2452554eeb1fcc2ecf9da6ada94f86ff2bd` |
| [codex-r7.md](file:///F:/codist/dispatch/DRW-0025/T01/codex-r7.md) / [codex-r7.json](file:///F:/codist/dispatch/DRW-0025/T01/codex-r7.json) | `verdict=fail`（P0=0, P1=0, P2=2） | `e95c65ef…` / `acc7e6ba…` |
| [blocked.md](file:///F:/codist/dispatch/DRW-0025/T01/blocked.md) | `STATUS: blocked` / `PROPOSE: fix-only` | 已更新 |

### 可执行的下一步（待督导裁定）

1. **授权 `fix-only`（推荐）**：允许仅改 `src/codist/supervisor.py`、`src/codist/codes.py`、`docs/DRAWING-CODES.md`、`tests/test_supervisor_budget.py` 修完两条 P2，复跑验证与 `codex-r8` 转 `pass` 后落 `report.md`。
2. **督导侧 `waive` / 挂 P2 债**：若督导将两条 P2 记入 `REVIEW-DEBT`（或推迟至 T06）并明确授权按 `codex-r7` 结果直接收口，则补写 `report.md`。
