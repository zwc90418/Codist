<!-- preflight: task=DRW-0025/T01 drawing=DRW-0025 stage=build write=dispatch/DRW-0025/T01/ -->

# T01 收口轮：把已通过的实现收成 `report.md`（不改代码）

你是本仓施工 worker，接的是 **T01** 的最后一轮。上一轮你因为一条 ARCH 红灯停下写了
`blocked.md`；那条红灯**已经由督导用 ARCH rev35 解决**（`supervisor` 与 `supervisor_config` 由
`planned` 转 `existing`，`arch_hash=95848892128073c1bc539c45d6b92d9ff9534b442265ac4c0f1c8a85dbebb3dd`，
账本 `arch.registered` seq 428）。现在开始**只做收口，不改一行业务代码**。

## 本轮唯一允许的写集

`dispatch/DRW-0025/T01/` 下的新文件：`run/12-*.out`、`run/13-*.out`、`codex-r7.md`、
`codex-r7.json`、`report.md`。**禁止**改 `src/**`、`tests/**`、`docs/**`、`prd/**`、`arch/**`、
`drawings/**`、`ledger/**`、`reviews/**`。若你认为必须改代码才能收口 → 写 `blocked.md`
（首行 `STATUS: blocked`，给 `PROPOSE: repair|fix-only|continue` + 理由），停手。

## 硬规矩

1. 不写 Git、不写账本事件、不跑 `codist.drawing check --stage full`。
2. **报告只能在评审产物落盘后写**：`codex-r7.md` 存在且 `report.md` 逐份引用它之前，不许创建 `report.md`。
3. 证据必须落盘到 `run/`，`report.md` 里给「命令 + 输出文件 + sha256」三元组。
4. 不跑全量套件（`unittest discover` 约 22 分钟、有长空转尾部，督导自己跑）。

## 要做的事

1. **逐字复跑 T01 的验收命令**（`drawings/DRW-0025.md` 机器块 `"T01"` 的 `steps[].run.cmd`），
   输出落 `run/12-verify-<n>-<slug>.out`，逐条 `exit=0`。至少覆盖：
   - `tests.test_supervisor_budget.Config.test_supervisor_section_roundtrip`
   - `tests.test_supervisor_budget.Config.test_invalid_supervisor_section_rejected`
   - `tests.test_supervisor_budget.SupervisorCli.test_unknown_subcommand_rejected`
   - `py -X utf8 -m codist.supervisor check-config --json`
   - 以及图里 T01 另外两条 `steps[].run.cmd`
2. **定向回归**（落 `run/13-targeted.out`）：
   `py -X utf8 -m unittest tests.test_supervisor_budget tests.test_agents_config tests.test_gate_decoupling tests.test_drawing_codes_have_fix tests.test_codes_have_fix tests.test_code_registry tests.test_capability_claim_binding tests.test_code_capability_trace`
3. **独立性自评审**（只读，不许跑套件）：
   ```
   codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0025/T01/codex-r7.md -
   ```
   提示从 stdin 传入，要求评审**本轮的交付集合**：`src/codist/supervisor.py`、`src/codist/supervisor_config.py`、
   `src/codist/agents_config.py`（净增 ≤0 且 ≤400 行）、`src/codist/config.py`、`src/codist/codes.py` 的 5 个
   `E_SUPERVISOR_*`、`docs/DRAWING-CODES.md` §9.9、`tests/test_supervisor_budget.py`、
   `tests/test_gate_decoupling.py`、`docs/capability-baseline.json`、`tests/fixtures/emitted-codes.json`。
   评审必须按 `P0/P1/P2` 分级并给 `verdict`；同时要求它把结论写成机器可读 JSON 到
   `dispatch/DRW-0025/T01/codex-r7.json`（形状照 `codex-r6.json`：`{"verdict","findings","summary"}`）。
4. **P0/P1 必须修完再复审**：若发现 P0/P1 且**落在 T01 写集内**，按规则修（这时允许改 `src/**`、
   `tests/**`），修完重跑第 1、2 步并追加 `codex-r8.md/.json`；若 P0/P1 不在 T01 写集内 → `blocked.md`。
5. **最后**写 `report.md`，格式：
   ```
   STATUS: done
   TASK: DRW-0025/T01
   ARCH: rev35 (95848892…)
   ## 交付物
   ## 证据（命令 / 输出文件 / sha256）
   ## 自评审（轮次、verdict、P0/P1/P2）
   ## 已知残留（不许隐瞒）
   ## 未做（明确列出）
   ```
   「已知残留」里必须写明以下三条（督导已确认，不是你的责任）：
   - `drawings/DRW-0025.md` 的 T06 步骤引用了 `tests/test_supervisor_budget.py` 里尚未创建的
     `SoftBudget/Breaker` 方法，`drawing check --stage list` 因此有 9 条 `E_CREATED_COVERAGE`；
     处置是出图纸 rev2 把 T06 的用例拆到独立文件（督导侧安排）。
   - `tests/test_agents_config.py` 的隔离修复同轮落盘（原先会写真实 `~/.codist/agents.json`）。
   - 全量套件与 12 道门由督导跑，不在你的证据集内。
