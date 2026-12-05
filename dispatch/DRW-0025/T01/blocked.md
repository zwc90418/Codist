STATUS: blocked
TASK: DRW-0025/T01
ARCH: rev35 (95848892128073c1bc539c45d6b92d9ff9534b442265ac4c0f1c8a85dbebb3dd)

PROPOSE: fix-only

# T01 收口轮阻塞：独立评审 `codex-r7` 给出 `verdict=fail`（P0=0 / P1=0 / P2=2）

## 1. 卡点与触发规则

- **对象**：`dispatch/DRW-0025/T01/codex-r7.json`（及 `codex-r7.md`）
- **规则**：
  1. 本轮合同（`dispatch/DRW-0025/T01/close-prompt.md`）**禁止**改 `src/**`、`tests/**`、`docs/**`；第 4 条仅在发现 **P0/P1** 时临时放开 `src/**` 与 `tests/**`，未对 **P2** 放行，也未放行 `docs/DRAWING-CODES.md`。
  2. `AGENTS.md` 硬规矩「worker 只申请，不自裁」与「P0/P1/P2 修完再复审」，以及 `docs/DISPATCH-TEMPLATE.md`「worker 不得自挂 P2 债或自行 `waive`」：在最新一轮评审为 `verdict: "fail"` 且有 2 条成立的 P2 finding 时，worker 不得自行忽略 P2 或擅写 `report.md`（`STATUS: done`）。

## 2. `codex-r7` 的两条 P2 Finding（已核实均成立）

| # | 严重度 | 位置 | 核实结论与问题 | 建议修复 |
|---|---|---|---|---|
| 1 | P2 | `src/codist/supervisor.py:27` | 成立：`_Parser(prog=...)` 未设 `allow_abbrev=False`，`run --he` 与 `check-config --he` 会被 argparse 当成 `--help` 退出 0，绕过未实现子命令拒绝与配置校验，违背 W-01 对非法参数报 `E_FIELD_OUT_OF_RANGE` 并退 2 的契约。 | `_Parser(prog="python -m codist.supervisor", allow_abbrev=False)`；在 `tests/test_supervisor_budget.py` 补 `check-config --he` / `run --he` 退 2、stdout 空、stderr 含 `E_FIELD_OUT_OF_RANGE` 的负例。 |
| 2 | P2 | `src/codist/codes.py:266`、`docs/DRAWING-CODES.md:619` | 成立：`E_SUPERVISOR_BUDGET_ACTION` 的 `fix` 写成「kill 不得绕过失联宽限与 timeout_s 兜底」，与 `drawings/DRW-0025.md:1731`（「`intervene --action kill` 即刻回收进程树……失联安全垫仅在超宽限且触及 `timeout_s` 时触发物理回收」）语义相反。 | 同步修正 `src/codist/codes.py:266` 与 `docs/DRAWING-CODES.md:619`：`intervene 只接受 --action kill 或 extend；kill 立即回收进程树，extend 必须带正整数 --extra-seconds，仅无人响应时的自动回收受失联宽限与 timeout_s 约束`。 |

## 3. 已完成的收口验证证据（全部绿灯）

> 说明：`drawings/DRW-0025.md` 机器块 `"T01"` 共 5 个步骤（`C-01`–`C-05`），其中 `C-01` 为初始红灯探针（已在 `run/01-c01-red.out` 留证，`AssertionError`），`C-02` 与 `C-01` 命令相同；下表逐字复跑了全部 4 条绿灯验收命令（`C-02`–`C-05`）及本轮定向回归。

| 项 | 命令 | 退出码 | 输出文件 | sha256 |
|---|---|---:|---|---|
| C-01（既有红证） | `py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_supervisor_section_roundtrip` | 1 | `dispatch/DRW-0025/T01/run/01-c01-red.out` | `004a32e0645a17f511265c566918d3bc77b4f632d1e9845b4dc10a5c91bcdce1` |
| C-02 | `py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_supervisor_section_roundtrip` | 0 | `dispatch/DRW-0025/T01/run/12-verify-2-c02-roundtrip.out` | `c88cb69492df07a61086dfb8b22435678d32f043a2ad6ee4d0ceb7596f8ffdd6` |
| C-03 | `py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_invalid_supervisor_section_rejected` | 0 | `dispatch/DRW-0025/T01/run/12-verify-3-c03-invalid-rejected.out` | `2dfeaf3fea2e18e247e1118cb5f2731c2b1e39d29f054172ee4ac36e29c4187c` |
| C-04 | `py -X utf8 -m codist.supervisor check-config --json` | 0 | `dispatch/DRW-0025/T01/run/12-verify-4-c04-check-config.out` | `355dfe583e5380ff745a5df31f5c61ff2a6f0d78ccaf3cb67ebfce0634df74c5` |
| C-05 | `py -X utf8 -m unittest tests.test_supervisor_budget.SupervisorCli.test_unknown_subcommand_rejected` | 0 | `dispatch/DRW-0025/T01/run/12-verify-5-c05-unknown-subcommand.out` | `003b5f9c03bdbe702e749bf4e94bb8d8c75c874f30a150c9c399fcdceca1afb2` |
| 定向回归（67 tests OK） | `py -X utf8 -m unittest tests.test_supervisor_budget tests.test_agents_config tests.test_gate_decoupling tests.test_drawing_codes_have_fix tests.test_codes_have_fix tests.test_code_registry tests.test_capability_claim_binding tests.test_code_capability_trace` | 0 | `dispatch/DRW-0025/T01/run/13-targeted.out` | `9ec2d83f6a163ff6811ea74b7f75b2452554eeb1fcc2ecf9da6ada94f86ff2bd` |
| 独立评审 r7（只读） | `codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0025/T01/codex-r7.md -` | 0 | `dispatch/DRW-0025/T01/codex-r7.md` | `e95c65efb99d21fd79cd06a373729cf7818ab035032158334cc654ce920ab6df` |
| 独立评审 r7 JSON | 同上结构化输出 | 0 | `dispatch/DRW-0025/T01/codex-r7.json` | `acc7e6ba52c30fbed6ce0e288315dbe979fd6927e039a478f020f83fdf2ffa46` |

## 4. 自评审汇总

- `codex-r1`..`codex-r6`：此前 6 轮最终 `codex-r6.json` 为 `verdict=pass`（P0=0, P1=0, P2=0）。
- `codex-r7`（本收口轮对 r6 后补齐的 baseline/codes/CLI 整体复审）：`verdict=fail`（P0=0, P1=0, P2=2）；除上述两条 P2 外，其余交付项（`agents_config.py` 400 行净增 0、`supervisor_config.py` 131 行、`config.py` 91 行、`docs/capability-baseline.json` 463 条摘要一致、`tests/fixtures/emitted-codes.json` 5 码有序登记）均确认无偏差。

## 5. 可执行的下一步（请督导裁定）

1. **方案 A（推荐，`PROPOSE: fix-only`）**：授权只修改上述 4 个文件（`src/codist/supervisor.py`、`src/codist/codes.py`、`docs/DRAWING-CODES.md`、`tests/test_supervisor_budget.py`），修完两条 P2 后复跑 T01 验收 + 定向回归并跑 `codex-r8.md/.json` 清零 P0/P1/P2，再落盘 `report.md`（`STATUS: done`）。
2. **方案 B（督导 `waive` 或挂 P2 债）**：若督导决定由督导侧将两条 P2 登记到 `reviews/REVIEW-DEBT.json`（或推迟到 T06 收口）并显式授权在 `codex-r7` 当前结果下收口，则按督导裁定直接生成 `report.md`。

## 6. 本轮守界与已知残留

- **守界**：本轮仅新建/更新 `dispatch/DRW-0025/T01/` 下 `run/12-verify-*.out`、`run/13-targeted.out`、`codex-r7.md`、`codex-r7.json`、`blocked.md`；**未创建 `report.md`**；未触碰 `src/**`、`tests/**`、`docs/**`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`；未写 Git、未写账本、未跑 `codist.drawing check --stage full`、未跑全量套件。
- **督导已确认的已知残留**：
  - `drawings/DRW-0025.md` 的 T06 步骤引用了 `tests/test_supervisor_budget.py` 尚未创建的 `SoftBudget/Breaker` 方法（`drawing check --stage list` 有 9 条 `E_CREATED_COVERAGE`），由督导侧出图纸 rev2 拆文件处置。
  - `tests/test_agents_config.py` 的隔离修复同轮落盘（原先会写真实 `~/.codist/agents.json`）。
  - 全量套件与 12 道门由督导负责运行。
