<!-- preflight: task=DRW-0025/T03 drawing=DRW-0025 stage=build write=src/codist/supervisor_reconcile.py,src/codist/supervisor_loop.py,tests/test_supervisor_loop.py,src/codist/ledger_core.py,src/codist/ledger_shapes.py -->

# T03：`supervisor_reconcile` 崩溃在途对账

你是本仓施工 worker。按 `drawings/DRW-0025.md`（rev1）的 **T03** 施工，交付 8 条步骤证据。
上游 pin：PRD **rev40**、ARCH **rev36**（`887f6081…`，`supervisor_loop` 已转正）。
T01/T02 已 `task.completed`（seq 429 / 432）；`src/codist/supervisor_loop.py` 397 行在盘上。

## 派工前置

`py -X utf8 -m codist.next --json` 的 `target` 应为 `DRW-0025/T03`（`task.activated` seq 433）。
先读 `src/codist/supervisor_loop.py`、`tests/test_supervisor_loop.py`（SingleInstance/Telemetry/LoopAndLogs 三类）
与 `src/codist/ledger_core.py` 的派发生命周期校验（`dispatch.started` / `dispatch.ended` 前置规则）。

## 硬规矩（违反任何一条本轮作废）

1. 只申请不自裁：图里说不清或要改白名单外文件 → `blocked.md`（`STATUS: blocked` + `PROPOSE:` + 理由）停手。
2. **禁止写**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`reqdiscuss/**`、
   `docs/plan.milestones.json`、`docs/MILESTONES.draft.md`、`docs/prd-contract-baseline.json`、
   `src/codist/arch_ratchet.py`、`src/codist/closure_model.py`、`src/codist/portability.py`。
3. 不写 Git、不写**仓库**账本（测试只在临时根里造账本）、不跑 `drawing check --stage full`、不跑全量套件。
4. 先红后绿：第一条 `Reconcile.test_orphan_with_envelope` 必须是**真失败**（`AssertionError`，非 `ImportError`）。
5. 报告只在评审产物落盘后写；`codex-r1.md`/`.json` 落盘并被 `report.md` 引用前不建 `report.md`。

## 本轮**预授权**的额外写集（图里没列，但 REQ-172 / ARCH rev33 已认定）

`dispatch.reconciled` 目前**不在** `ledger_core` 的事件闭集里。REQ-172 明确要求
「无信封死补 `dispatch.reconciled{dispatch_id, reason:"supervisor_interrupted"}`（M9 加性闭集、非 ARCH 禁区）」，
所以**准你在本轮**：

- `src/codist/ledger_core.py`：把 `dispatch.reconciled` 加入事件闭集与 `allowed_roles`（角色按既有派发事件口径，
  由你判断后写进 `report.md`）；
- `src/codist/ledger_shapes.py`：登记必填 `dispatch_id`、`reason`（`reason` 只允许 `"supervisor_interrupted"`，
  多值就 fail-closed 拒收）；
- 若确需新错误码 → 走 `codes.py` + `docs/DRAWING-CODES.md` 同轮登记，并在 `report.md` 单列一节说明。

**明确不许**：让 `dispatch.reconciled` 冒充 `dispatch.ended`、改 `DISPATCH_OUTCOMES`、让 fold 因它扣
`attempts`/退避（REQ-172 要求「fold 关在途免 attempts 退避」）。

## 交付（按图 T03 的 8 步）

1. `src/codist/supervisor_reconcile.py`（domain，≤400 行）：冷启动一次性对账，由 `supervisor_loop` 在**持锁后**
   首轮单向调用；三支：
   - 悬空 `dispatch.started` + `run/inbox/<run_id>.done.json` 完整信封 → 无损补记 `dispatch.ended`；
   - 无信封且子进程已消亡 → 补 `dispatch.reconciled{reason:"supervisor_interrupted"}`，**不写** `dispatch.ended`；
   - 无信封但子进程仍活 → 既不结算也不重派，等待自然终态。
   - 信封损坏/截断 → fail-closed 拒收（`E_TYPE_MISMATCH`），**不**伪造 `dispatch.ended`，不污染账本。
2. `tests/test_supervisor_loop.py` 追加 `Reconcile` 类，7 个用例名必须与图里 `steps[].run.cmd` 逐字一致；
   外加最后两步的回归（`SingleInstance`、`Telemetry`）保持绿。
3. 时钟注入：不得读系统墙钟；子进程存活性判定也要可注入（测试里用假 PID 探测器，别真起进程再杀）。

## 自评审（只读；**必须按契约范围判**）

```
codex exec -m gpt-6.2-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0025/T03/codex-r1.md -
```
**提示里必须写死这条判据**：每条 finding 都要能引用图里 T03 的 `expect`/`must_not` 或 PRD `AC-198`
具体子条款；引用不上的只能标 `advisory`（不进 `verdict` 的 P0/P1）。这是督导裁定 R2 的产物
（`dispatch/DRW-0025/T02/known-risks.md` 记录过上一轮范围外扩的代价）。
`codex-r1.json` 形状照 `dispatch/DRW-0025/T01/codex-r8.json`，`findings` 里带 `"scope": "contract"|"advisory"`。

## 证据落盘

`dispatch/DRW-0025/T03/run/01..08-*.out` + `09-targeted.out`
（`py -X utf8 -m unittest tests.test_supervisor_loop tests.test_supervisor_budget`）+ `10-arch-check.out`
（`py -X utf8 -m codist.arch check arch/ARCH-0001.md`，要求 0 findings）。
