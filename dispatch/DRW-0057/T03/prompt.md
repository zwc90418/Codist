# DRW-0057 / T03 施工合同：到期债逐条对账（AC-223）

本班职责：**只做 `drawings/DRW-0057.md` 的 T03**（`REQ-197` / `AC-223`，4 条 case）。做完写 `dispatch/DRW-0057/T03/report.md`。不碰 T01/T02/T04，不改图纸，不写账本，不注册。

> **前置已满足**：T01/T02 已受理（seq 1529/1532）；`closure_debt` 已在 ARCH rev59 预登记为 planned，施工期 `arch check` 对已落盘的新文件只给 `W_ARCH_PLANNED_MATERIALIZED` 警告（exit 0），**不要**去改 ARCH、不要申请 provisional。

## 0. 先读

1. `drawings/DRW-0057.md` 的 T03 段（steps C-10..C-13、deliverables D-07/D-08/D-09、写集与 `modified.reason`）。
2. `prd/PRD-0001.md` 机器块里的 `REQ-197` 与 `AC-223` 原文。
3. `dispatch/DRW-0057/T02/report-r5.md`（上一任务的口径；它踩过的"写集漏了被行为变化打到的既有测试"的坑）。

## 1. 写集（越界即废）

允许写：新建 `src/codist/closure_debt.py`、`tests/test_m10_debt.py`、`docs/M10A-debt-reconciliation.md`；修改（净变化 ≤0）`src/codist/plan_inputs.py`（当前 230 行，通用上限 400）。

**预扫描结果**（我替你查过：这些既有测试会碰到 `plan_inputs`/债表读取，若你的改法让它们红，**先停下问督导**，不要自行扩大写集）：`tests/test_plan.py`、`tests/test_plan_report.py`、`tests/test_plan_segments.py`、`tests/test_gate_decoupling.py`、`tests/test_closure_replay_basis.py`。

## 2. 要交付的行为（对应 AC-223/c1..c4）

- **c1**：`closure_debt` 在**实际收口日**跑 `prd check` 得 exit 0，并分别核对 PRD 契约基线与 ARCH 三张例外表；这是督导收口前**必跑的只读前置**（只读：不写账本、不改任何文件、不注册）。
- **c2**：通用到期债**逐条**有可核处置——清偿证据、REQ-185 性质豁免、或 REQ-188 裁决；漏一项即拒。`REVIEW-DEBT` 的 46 条历史占位按 REQ-187 **只核原状与 due 格式**，不改、不重跑。
- **c3**：**禁止批量改 due**：对照原快照，批量顺延一律拒（即使改后的日期都未到）。
- **c4**：`AC-40/43/46/47` **单列**，各自独立授权、理由与 M10 到期目标；获准顺延或普通裁决**都不等于清偿**，每笔必须另核实证或 REQ-185 独立性质豁免。

## 3. 必须自证（命令与退出码贴进回执）

1. 四条单测：`tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close` / `test_each_due_debt_disposed` / `test_batch_due_shift_rejected` / `test_four_urgent_debts_require_separate_settlement`。
2. 相邻套件：`tests.test_plan`、`tests.test_plan_report`、`tests.test_plan_segments`、`tests.test_gate_decoupling`、`tests.test_closure_replay_basis`（有红就报，先别自行扩写集）。
3. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass。
4. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0。
5. 逐文件行数前后。

## 4. 硬约束

- 不许 `skip`/`expectedFailure`/放宽既有断言。
- 真实账本、`reviews/REVIEW-DEBT.json`、`docs/` 下的债表**只读**，不写。
- 自评审跑不了就照实写"未跑"，不得伪造结论。
- **超出写集的改动先停下问**（这条上一任务已经踩过）。

## 5. 回执

`dispatch/DRW-0057/T03/report.md`：四条 case 各自的实现落点与证据命令/退出码 → 行数表 → 你**读了哪些**既有债表/契约基线、判断依据是什么 → 未做的事 → 卡住就写清卡在哪条规则的哪个对象。
