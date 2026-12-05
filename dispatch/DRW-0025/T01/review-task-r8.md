# DRW-0025/T01 独立只读评审（r8：裁定 R3 对 codex-r7 两条 P2 的复核）

你是独立评审者，**只读**：不运行 `unittest` / `pytest` / `discover`，不写文件、不写 Git、不写账本。

## 背景

`codex-r7` 结论 `fail`：`P0=0 / P1=0 / P2=2 / P3=0`。督导裁定 R3（`dispatch/DRW-0025/T01/fix-prompt-3.md`）按 `fix-only` 授权只改四个文件：
`src/codist/supervisor.py`、`src/codist/codes.py`、`docs/DRAWING-CODES.md`、`tests/test_supervisor_budget.py`。

已做改动：

1. **P2-1（`src/codist/supervisor.py:27` + `tests/test_supervisor_budget.py`）**：
   - 顶层 `_Parser(prog="python -m codist.supervisor", allow_abbrev=False)` 关闭长选项缩写。
   - `tests/test_supervisor_budget.py` 新增负例断言：`["check-config", "--he"]` 与 `["run", "--he"]` 均退出 2、stdout 为空、stderr 含 `E_FIELD_OUT_OF_RANGE`、工作区快照不变；同时保留 `["--help"]` 与 `["check-config", "--help"]` 退 0、`doctor._capture_parser` 截获校验、以及 `run`/`logs`/`queue`/`wait`/`intervene` 未实现子命令拒绝用例。
2. **P2-2（`src/codist/codes.py:266` + `docs/DRAWING-CODES.md:619`）**：
   - 将 `E_SUPERVISOR_BUDGET_ACTION` 的 `fix` 两处同步改为：
     `人工 --action kill 立即回收进程树；--action extend 必须带正整数 --extra-seconds；只有无人响应时的自动回收才须同时满足失联宽限与 timeout_s`
   - 码表其它条目、顺序及 `tests/fixtures/emitted-codes.json` 未改。

## 本轮重点

1. P2-1 是否彻底修复：`check-config --he` 与 `run --he` 均按 W-01 退 2、stdout 空、stderr 含 `E_FIELD_OUT_OF_RANGE`；`--help` / `-h` / `check-config --help` 仍正常退 0；`doctor._capture_parser` 仍正常截获；空 argv、未知子命令、未实现子命令、缺 `--root` 值等路径无回归。
2. P2-2 是否彻底修复：`src/codist/codes.py:266` 与 `docs/DRAWING-CODES.md:619` 逐字一致，与 `drawings/DRW-0025.md:1731` 的人工 `--action kill` 即刻回收、仅无人响应自动回收须满足失联宽限与 `timeout_s` 合同一致，未改动其它码与顺序。
3. 授权范围与既有合同是否守住：本轮只改了 R3 授权的四个文件；`agents_config.py` 仍 400 行、净增 0；`docs/capability-baseline.json`、`tests/test_gate_decoupling.py`、`tests/fixtures/emitted-codes.json` 未改；按 `drawings/DRW-0025.md` L38–40/L494 合同，本图涉及的 `src/codist/*.py` 模块（`supervisor.py`、`supervisor_config.py`、`agents_config.py`、`codes.py`、`config.py`）与 `tests/test_supervisor_budget.py` 均 ≤400 行（存量码表文档 `docs/DRAWING-CODES.md` 仅原地替换第 619 行，本轮净增 0 行）。
4. 核对 `run/14-*`、`run/15-*` 与 `run/gates.log` 收据是否齐全且真实（T01 五条 `steps[].run.cmd` 全部 exit=0；定向 5 组测试 36/36 OK；`codist.arch check arch/ARCH-0001.md` exit=0 且无 `W_ARCH_PLANNED_MATERIALIZED`）。
5. 只报 P0/P1/P2；没有新问题就 `verdict="pass"` 且 `findings=[]`，不要为凑数列 P3。

## 可读证据（只读）

- `dispatch/DRW-0025/T01/fix-prompt-3.md`
- `dispatch/DRW-0025/T01/codex-r7.md`
- `drawings/DRW-0025.md`（T01 约 L489–600、T06 约 L1726–1751）
- `src/codist/supervisor.py`
- `src/codist/codes.py`（L248–268）
- `docs/DRAWING-CODES.md`（§9.9 约 L611–622）
- `tests/test_supervisor_budget.py`
- `dispatch/DRW-0025/T01/run/14-c01-roundtrip.out`
- `dispatch/DRW-0025/T01/run/14-c02-roundtrip.out`
- `dispatch/DRW-0025/T01/run/14-c03-invalid-rejected.out`
- `dispatch/DRW-0025/T01/run/14-c04-check-config.out`
- `dispatch/DRW-0025/T01/run/14-c05-unknown-subcommand.out`
- `dispatch/DRW-0025/T01/run/15-targeted.out`
- `dispatch/DRW-0025/T01/run/15-arch-check.out`
- `dispatch/DRW-0025/T01/run/gates.log`

## 输出（JSON，不要 markdown 围栏）

```
{"verdict":"pass|pass-with-notes|fail",
 "findings":[{"severity":"P0|P1|P2|P3","path":"仓库相对路径:行号","evidence":"...","fix":"..."}],
 "summary":"..."}
```

- 没有 finding 就 `"findings":[]`；不要为凑数列 P3。
