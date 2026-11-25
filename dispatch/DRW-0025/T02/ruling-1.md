<!-- preflight: task=DRW-0025/T02 drawing=DRW-0025 stage=build write=src/codist/supervisor.py,src/codist/supervisor_loop.py,tests/test_supervisor_loop.py,tests/test_supervisor_budget.py,docs/capability-baseline.json,tests/test_code_capability_trace.py,tests/test_capability_claim_binding.py -->

# 裁定 R1（T02）：两条都准，按下面口径做

你 `blocked.md` 里的两条都成立，督导接受。开工前只加这三条口径，其余按原 `prompt.md`。

## 1. `tests/test_supervisor_budget.py:255` 准收缩

`SupervisorCli.test_unknown_subcommand_rejected` 里 `("run", "logs", "queue", "wait", "intervene")`
收缩为 **`("queue", "wait", "intervene")`**，断言保持不变（退 2、stderr 含 `not implemented`）。
**不要**给 `run`/`logs` 在这里补正向用例——正向覆盖归你的 `tests/test_supervisor_loop.py`。

## 2. 能力基线准同步追加，`claimed_by` 一律 `REQ-172`

`docs/capability-baseline.json` 里追加本轮真实新增的 CLI 能力（按 `checklist.py` 的 AST 枚举口径），
`claimed_by` **统一 `REQ-172`**（它正是锁/tick/心跳/零账/轮转/logs 那条需求）：

- 子命令 `logs`，参数 `--tail`、`--since`、`--level`；
- 子命令 `run` 的 `--max-ticks`（**准暴露**：测试要能驱动有限 tick，避免真实长驻）；
- 若 AST 还枚举出其它本轮真实新增的参数，一并按同一 `claimed_by` 追加。

同步把 `tests/test_code_capability_trace.py`、`tests/test_capability_claim_binding.py` 里
因条数/清单变化而失效的**常量**改成新值；**断言口径不许放松**（不许改成「大于等于」「子集」）。
`PRE_T1_*` 之类既有冻结集合、以及他人的 `claimed_by` 一行都不许动。

## 3. 其它不变

- 先红后绿、只申请不自裁、不写 Git/账本、报告只在评审落盘后写——原 `prompt.md` 的六条硬规矩全部有效。
- 判据自检：改完自己跑
  `py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_budget tests.test_code_capability_trace tests.test_capability_claim_binding tests.test_agents_config`
  必须 `exit=0`，落 `run/05-targeted.out`；再按原计划跑 `C-01…C-04` 与 `codex-r1`。
