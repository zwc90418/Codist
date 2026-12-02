# 施工：DRW-0058 / T02「A3 红绿配对 + A4 编写期负例阻断 + A6 退役 replay-basis」

你是施工 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0058 rev1**，T02（T01 已受理后激活）。

## 一句话

新建 `src/codist/gate_pairing.py`（domain 纯函数，≤400），承载**红绿配对单元（A3）**与**编写期负例阻断（A4）**；并删除 `replay-basis` 的**代码**过渡实现（A6，`plan_inputs.py` 净减约 58 行），不动 `docs/closure/replay-basis/` 历史文件。

## 先读

1. `drawings/DRW-0058.md` 的 **T02** 块：`D-08…D-14`、3 个 step（C-03…C-05）与 `must_not`、`done_when`。
2. 散文 §T02 与 §回填与退役计划；`dispatch/M10/investigation-gate-consistency.md`（**A3 的判据以它为准**）。
3. `prd/PRD-0001.md` 的 `REQ-195`/`AC-221` 原文（c3/c4/c5）。
4. 现状：`src/codist/closure_model.py`（T01 已接 `closure_policy`）、`src/codist/drawing_checks.py`、`src/codist/plan_inputs.py`、`src/codist/closure.py`、`tests/test_m10_gate_consistency.py`、`tests/test_closure_replay_basis.py`。

## A3 判据（**必须按调查的结论**，不许退回运行时采集）

- 配对键 = **已钉图纸版本/哈希 + 完整任务坐标 + 同一窄断言命令**；`intent` 是红/绿两个**互补角色**，不是两边必须相等的键。
- **修前红**必须由**既有派发收据**证明（复用 `worker_receipt._verify_red_evidence` 的判据：命令、预期非零实际退出、输出摘要、修前记录）；`red_refs` 只是步骤引用，不能单独当失败收据；不能用修后复跑倒推修前失败。
- **修后绿**：同任务同窄命令、`intent=green`、预期与实际均 0、未跳过/未隔离失败、证据可定位；带 `expect_code` 的永久负例不得翻绿。
- **同一断言**：接受可识别的单一精确测试方法，或身份明确的单断言命令；同模块/同类/`discover`/多目标/过滤器/跨图/跨版都不算；同一红证据不得被多次消费成多个红绿对。
- `intent` 在 `step` 上、不在 `run` 内：`closure._l1_inputs` 的投影必须**显式带上 `intent`**（调查点名的接线细节）。
- **禁止**任何运行时 test-id 采集、`-c` 包装、按模块名猜包含关系。

## A4 编写期负例阻断

- 对 **@7 及以上的新候选**在 `drawing check --stage list/full` 阶段阻断两类坏负例：① 任务内 `intent=red`（无 `expect_code`）缺少同任务同断言的窄 `intent=green` 配对步骤 → `E_STEP_INTENT`；② `architecture.wiring[].negative` 把"修前会红、修好即绿"的红探针或未修整套件当永久负例（W-08 型号）→ `E_STEP_INTENT`。
- **不得追溯打红已注册图纸**：已注册 revision 的既有判定不变（用注册事实/候选阶段区分）；`DRW-0054/0055/0056/0057/0058/0059/0060` 的 `drawing check --stage full` 必须仍 pass，改不了就停手报数。

## A6 退役

- 删 `plan_inputs.py` 的 `REPLAY_BASIS_SCHEMA`/`REPLAY_BASIS_DIR`/`REPLAY_PAIR_SUFFIX`/`read_replay_basis`/`_basis_str`/`apply_replay_basis` 与 `closure._l1_inputs` 对它的调用；**不动** `docs/closure/replay-basis/**`。
- `tests/test_closure_replay_basis.py` 改为退役回归测试：证明过渡函数已移除、收口不读 `replay-basis/`，且依托 T01 的 `task.accepted.basis` 与两栏判定仍给确定性结论。

## 约束

- 写集：`src/codist/gate_pairing.py`（新）、`src/codist/closure_model.py`、`src/codist/drawing_checks.py`、`src/codist/plan_inputs.py`、`src/codist/closure.py`、`tests/test_m10_gate_consistency.py`、`tests/test_closure_replay_basis.py`、`dispatch/DRW-0058/T02/**`。
- 行数：`gate_pairing ≤400`；`closure_model ≤936`、`drawing_checks ≤2362`、`closure ≤1512`（比现状再留 1 行）、`plan_inputs ≤172`；超了停手报数。
- 不新增事件类型、不写账本/图纸/ARCH/PRD/reviews/dispatch 其它目录、不碰 `review*.py`/`supervisor*.py`/`ledger_shapes.py`/`ledger_store.py`（DRW-0060 写集）。
- 不删 AC-221 业务断言；历史文件只读。

## 自证（命令 + 退出码 + 输出贴 report）

```
py -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_pairing_unit                 # C-03 -> 0
py -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_negative_blocks_at_authoring # C-04 -> 0
py -X utf8 -m unittest tests.test_m10_gate_consistency.GateConsistency.test_replay_basis_retired          # C-05 -> 0
py -X utf8 -m unittest tests.test_m10_gate_consistency                                                  # 全量 -> 0
py -X utf8 -m unittest tests.test_closure_replay_basis tests.test_closure_idempotent                     # 回归 -> 0
py -X utf8 -m unittest tests.test_m10_debt tests.test_gate_decoupling                                    # 回归 -> 0
py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root . --stage full --now 2026-12-02T12:50:00+08:00
py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage full --now 2026-12-02T12:50:00+08:00
py -X utf8 -m codist.drawing check drawings/DRW-0058.md --root . --stage full --now 2026-12-02T12:50:00+08:00
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .                                              # -> 0
(Get-Content src/codist/gate_pairing.py).Count; (Get-Content src/codist/closure_model.py).Count; (Get-Content src/codist/plan_inputs.py).Count
git diff --check
```

## 评审与回执

- 自评审：`py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0058/T02/review-task-r1.md --out dispatch/DRW-0058/T02/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `pass` 前只写 `blocked.md`；pass 后 `report.md`（首行 `STATUS: done`）：①配对键与红证据来源 ②A4 如何不追溯打红已注册图 ③A6 删了哪些函数 ④三张已注册图 `drawing check` 输出 ⑤行数 ⑥剩余风险。
