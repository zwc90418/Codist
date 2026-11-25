STATUS: blocked
TASK: DRW-0025/T02
DRAWING: DRW-0025 rev1 (bfc7db209fc36478d7e8e136bdd4e8b0029a6bc5687476da0d23b45e02897c3e)
PRD: PRD-0001 rev40
ARCH: ARCH-0001 rev35 (95848892128073c1bc539c45d6b92d9ff9534b442265ac4c0f1c8a85dbebb3dd)

PROPOSE: repair

# T02 施工前置阻塞：实现 `run`/`logs` 需同步收缩既有测试 `tests/test_supervisor_budget.py:255`（不在本轮写集）

## 1. 卡点与触发规则

- **派工前置核对**：`py -X utf8 -m codist.next --json` 已确认返回 `target: "DRW-0025/T02"`、`stage: "dispatch"`、`task_kind: "build"`、`worker_type: "code"`，前置一致。
- **硬阻塞对象**：`tests/test_supervisor_budget.py:255-263`（`SupervisorCli.test_unknown_subcommand_rejected`）。
- **触发规则**：
  1. `dispatch/DRW-0025/T02/prompt.md` 硬规矩 1（「只申请不自裁：图里说不清、或要改图里没列的既有文件 → 写 `blocked.md`，停手」）与硬规矩 2（本轮授权写集仅 3 个文件：`src/codist/supervisor_loop.py`、`src/codist/supervisor.py`、`tests/test_supervisor_loop.py`，对应 `drawings/DRW-0025.md:900-915`）。
  2. T02 要求在 `src/codist/supervisor.py` 真正实现 `run` 与 `logs` 子命令，并在 `run/05-targeted.out` 跑通定向回归：
     `py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_budget tests.test_agents_config`。

## 2. 阻塞事实（file:line 原文）

### 阻塞 1（硬阻塞，直接导致 `run/05-targeted.out` 必红）

`tests/test_supervisor_budget.py:255-263`（T01 落盘，不在 T02 写集）：

```python
        for command in ("run", "logs", "queue", "wait", "intervene"):
            with self.subTest(command=command):
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = supervisor.main([command])
                self.assertEqual(code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn("not implemented", stderr.getvalue())
        self.assertEqual(self.snapshot(), before)
```

- 一旦 T02 按图纸要求在 `src/codist/supervisor.py` 实现 `run` 与 `logs`，调用 `supervisor.main(["run"])` 与 `supervisor.main(["logs"])` 将走真实命令逻辑，**不再**在 `stderr` 输出 `"not implemented"`。
- 因此 `tests.test_supervisor_budget.SupervisorCli.test_unknown_subcommand_rejected` 的 `command='run'` 与 `command='logs'` 两个子用例必然失败，导致 T02 必跑定向回归 `05-targeted.out` 无法通过。
- 注：同文件其余断言（L272 `["check-config", "--he"]`/`["run", "--he"]` 退 2 报 `E_FIELD_OUT_OF_RANGE`、L283–296 `doctor._capture_parser` 与 `--help`、L305–315 码表核对）均与 T02 实现兼容，**无需**改动。

### 顺带提请一并裁定的两项预期治理摩擦（避免二次阻塞）

为减少往返，开工前同步核查了以下两处只读事实，请督导在同份裁定里一并明确口径：

1. **能力基线（`docs/capability-baseline.json` + `tests/test_code_capability_trace.py:47` + `tests/test_capability_claim_binding.py:59-60`）**：
   - `src/codist/checklist.py:389-400`（`enumerate_inventory`）按 AST 扫描 `src/codist/supervisor.py` 中所有 `add_parser(...)` 与 `add_argument("--...")`。
   - 目前基线（463 条）仅登记了 `codist.supervisor` 的 4 条能力：`cli:codist.supervisor`、`#opt:--json`、`#opt:--project`、`#opt:--root`。
   - T02 为 `logs` 新增 `--tail` / `--since` / `--level`（以及若 `run` 增加 CLI 开关 `--max-ticks` 或使用 `add_parser` 注册子命令）后，`enumerate_inventory()` 会产生新条目，督导侧跑全量套件时将命中 `test_code_capability_trace` 与 `test_capability_claim_binding`（与 T01 `ruling-2.md` §1 同类）。
   - 请明确：
     - **选项 A**：本轮维持最小写集，**不碰** `docs/capability-baseline.json` 与上述两个基线测试（由督导侧在 T02 验收/收口批统一更新）；
     - **选项 B**：授权本轮同步追加 T02 新增的 `cli:codist.supervisor#...` 条目并更新冻结摘要与计数（请顺带指定 `claimed_by` 口径，如 `REQ-172` 或 `infrastructure:DRW-0025/T02`），并明确 `run` 的测试停止入口是否需要 CLI 参数 `--max-ticks`（抑或仅保留 Python 回调注入以减少公开 CLI 开关）。
2. **`ARCH-0001.md` rev35 中 `supervisor_loop` 仍为 `planned`**：
   - `arch/ARCH-0001.md:2359-2362` 将 `supervisor_loop` 标为 `planned`；T02 落盘 `src/codist/supervisor_loop.py` 后，`codist.arch check` 将报预期告警 `W_ARCH_PLANNED_MATERIALIZED`（退出 0，非 error），严格完备性检查会报 `E_ARCH_MODULE_UNMAPPED`。本轮按禁写规矩**不碰 `arch/**`**，仅提前备注确认沿用 T01 裁定口径。

## 3. 可执行的下一步（请督导裁定）

1. **必须裁定（解阻塞 1）**：授权在 T02 写集中增加 1 处定向改动——仅将 `tests/test_supervisor_budget.py:255` 的未实现子命令列表从 `("run", "logs", "queue", "wait", "intervene")` 收缩为 `("queue", "wait", "intervene")`，其余所有断言与行数一字不动。
2. **可选一并裁定（治理摩擦 1）**：明确能力基线三文件采用 **选项 A（留督导/收口批）** 还是 **选项 B（授权本轮同步更新）**，以及 `run` 是否暴露 `--max-ticks` CLI 参数。

收到裁定后，立即从 `C-01` 真红探针开工，完成 `C-01…C-04`、`05-targeted.out` 与只读 `codex` 自评审（P0/P1/P2 清零），再写 `report.md`。

## 4. 守界声明

- 本轮尚未创建或修改任何仓库源码、测试或文档文件；未创建 `report.md`；未写 Git；未写账本；未跑全量套件与 `codist.drawing check --stage full`。
- 唯一写入文件：`dispatch/DRW-0025/T02/blocked.md`。
