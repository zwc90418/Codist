# T01：supervisor CLI 骨架 + agents.json 的 supervisor 段 + 督导错误码登记

你是本仓施工 worker。按 `drawings/DRW-0025.md`（**rev1**，`drawing_hash=bfc7db20…`，`drawing.activated` seq 426）
的 **T01** 施工，只交付 T01 的 5 条证据 `C-01…C-05`（`AC-202/c1` 的配置面；`c2/c3/c4` 由 T06 收口，你不要碰软预算与熔断的运行期）。
上游 pin：PRD **rev40**（`prd_hash=54fae0af…`）、ARCH **rev34**（`4e52872e…`）。

## 派工前置（先自查，不符就停手报 `BLOCK_`）

- `py -m codist.next --json` 应指向 `DRW-0025/T01`；`drawings/REGISTRY.json` 里有 DRW-0025 rev1。
- T01 是 `entry`，没有前置任务；T02–T06 不要提前动。

## 硬规矩（违反任何一条本轮作废）

1. **只申请不自裁**：图里说不清、或要改图里没列的既有文件 → 写 `blocked.md`，首行 `STATUS: blocked`，
   给 `PROPOSE: repair|fix-only|continue` + 理由，停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、
   `docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、
   `src/codist/arch_ratchet.py`、`src/codist/closure_model.py`、`src/codist/portability.py`。
3. **不写 Git**；不跑 `codist.drawing check --stage full`；不写账本事件。
4. **先红后绿**：`C-01` 必须是**真失败**——测试文件已存在、调用真实接缝（`codist.config` / `agents_config`）、
   因断言失败而红（`AssertionError`），**不许**是 `ModuleNotFoundError` / `ImportError` / 恒真断言。
5. **报告只能在评审产物落盘后写**：`codex-r1.md`（及修完后的 `codex-r2.md`）存在并被 `report.md` 逐份引用之前，
   不要创建 `report.md`；卡住只能写 `blocked.md`。
6. **`gates.log` 只许命令追加**：人工补记必须带 `ANNOTATION` 且不写精确时刻。

## 要读

- `drawings/DRW-0025.md` 机器块里 `"T01"`：`steps[].run.cmd` 就是**逐字验收命令**，`expected[]`/`must_not[]`/`deliverables[]` 是合同。
- `prd/PRD-0001.md` 的 `REQ-176`、`AC-202`（`verify.cases` 的 `expected.run` 与 `criterion`）。
- 现有实现：`src/codist/agents_config.py`（**已贴 400 行上限**）、`src/codist/config.py`、
  `src/codist/codes.py`（`OTHER_CODES`）、`docs/DRAWING-CODES.md`、`tests/test_agents_config.py`、`tests/test_config.py`。
- 先例：`dispatch/DRW-0024/T01/prompt.md` 的写法与 `dispatch/M8/M8B/dry-run-disposition3.md` 的相关处置。

## 交付

1. `src/codist/supervisor_config.py`（**新文件，≤400 行**，domain）：`agents.json` 可选 `supervisor` 段的
   数据模型 + 默认值 + 全局/项目级层级合并 + 严格校验（`task_budget_s`（含四类 stage 覆写）、`max_duty_dispatches`、
   `on_breaker`、`stall_timeout_s`、`tick_s`、`heartbeat_s`），**缺省 `supervisor` 段时旧配置零改动兼容**。
2. `src/codist/agents_config.py`（改）：**薄接入**——把 supervisor 段解析委托给新模块，
   **改后严格 ≤400 行且净增 ≤0**（先腾再增）。`src/codist/config.py` 同理透传读写/校验视图。
3. `src/codist/codes.py` + `docs/DRAWING-CODES.md`：登记 `E_SUPERVISOR_ALREADY_RUNNING`、`E_SUPERVISOR_QUEUE_INVALID`、
   `E_SUPERVISOR_QUEUE_CYCLE`、`E_SUPERVISOR_WAKE_INVALID`、`E_SUPERVISOR_BUDGET_ACTION`，**每码带可执行 `fix`**，
   两处逐条一致。
4. `src/codist/supervisor.py`（**新文件，≤400 行**，cli）：`python -m codist.supervisor`
   注册 `check-config/run/logs/queue/wait/intervene` 子命令骨架（本轮只实现 `check-config --json`，
   其余子命令给出明确「尚未实现」的拒绝码，不要留假成功路径）。
5. `tests/test_supervisor_budget.py`：类名与方法名**必须逐字**是
   `Config.test_supervisor_section_roundtrip`、`Config.test_invalid_supervisor_section_rejected`、
   `SupervisorCli.test_unknown_subcommand_rejected`（T06 会往同一文件追加预算/熔断用例，别改这三个的名字）。

## 证据（逐条落 `dispatch/DRW-0025/T01/run/NN-<slug>.out`，退出码写进 `run/gates.log`）

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_supervisor_section_roundtrip   # C-01 先红（1）→ C-02 后绿（0）
py -X utf8 -m unittest tests.test_supervisor_budget.Config.test_invalid_supervisor_section_rejected
py -X utf8 -m codist.supervisor check-config --json
py -X utf8 -m unittest tests.test_supervisor_budget.SupervisorCli.test_unknown_subcommand_rejected
py -X utf8 -m unittest discover -s tests -t .          # 全量必须 0 红
py -X utf8 -m codist.arch check arch/ARCH-0001.md      # 只允许预算类 warn
```

## 自评审（P0/P1/P2 清零才算完）

自写题目 `dispatch/DRW-0025/T01/review-task-r1.md`（只读、不跑测试套件），然后：

```powershell
py scripts/review.py --prompt-file dispatch/DRW-0025/T01/review-task-r1.md `
  --out dispatch/DRW-0025/T01/codex-r1.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2
```

若该命令因沙箱权限失败（`os error 5` / EPERM），**不要自己换路子**：写 `blocked.md` 记下原文，督导会另跑
`py scripts/review_sandbox.py`。P0/P1/P2 修完再跑 `codex-r2.json`。

## 回执

`dispatch/DRW-0025/T01/report.md`，首行 `STATUS: done`（或 `blocked.md`），含：
结论；改了哪些文件与净行数（`agents_config.py`、`config.py` 必须给出改后行数与净增）；`C-01` 的真红证据（断言原文）；
`C-02…C-05` 的命令 + 退出码 + 关键输出；全量套件结果（`Ran N tests`、失败数）；评审文件路径与各轮 P0/P1/P2 计数
（必须与落盘文件逐字一致）；明确写「没碰 prd/arch/drawings/ledger/reviews/reqdiscuss」「没 Git」「没跑 --stage full」。
