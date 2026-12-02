STATUS: done

# DRW-0057 / T03 r3 完工回执（AC-223 到期债逐条对账——先绑定，再执行）

## 0. 结论与对 `report-r2.md` 的更正

- **外部独立复审已通过**：第 1 轮 `dispatch/DRW-0057/T03/astra-r3.md`（`fail`，P0=0 P1=2 P2=2）提出 4 项问题，逐项修复并澄清共享工作树归属后，第 2 轮 `dispatch/DRW-0057/T03/astra-r3-2.md` 结论为 **`VERDICT: pass`（`COUNTS: P0=0 P1=0 P2=0 P3=0`）**。未覆盖任何历史评审文件。
- **更正 `dispatch/DRW-0057/T03/report-r2.md:1`**：r2 将“提交者手造自洽收据 + 伪 `review.received`/`task.accepted` 受理链”当作八笔普通债全清，且把总绿断言改成了总出口 `2`。本轮（r3）已删除伪受理链，改为**先绑定（冻结债键 + 已注册制品 pin + 原规则），再现场执行只读判据**；收据与原件仅作待核主张；并将 `main()` 出口码映射与业务可达性拆开独立测试。
- **写集洁净**：仅改动 `src/codist/closure_debt.py`（428 行）、`tests/test_m10_debt.py`（649 行）、`docs/M10A-debt-reconciliation.md`（57 行）以及 `dispatch/DRW-0057/T03/` 下的 r3 评审/回执文件。未碰 `src/codist/plan_inputs.py`（仍 230 行）、`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/closure/**`、`src/codist/evidence_waiver.py`、`src/codist/closure.py` 及其他测试，未做任何 Git 写操作。

## 1. 改动映射（改在哪 → 满足 AC-223/cN → 反例杀死变异）

| 改动位置 | 对应判据 / 要求 | 实现要点 | 杀死变异的测试与反例 |
|---|---|---|---|
| `src/codist/closure_debt.py:165-174` (`_artifact_block`)、`:176-202` (`_verify_prd`) | AC-223/c1、c2、c4；§2.1、§2.2 | 先验该 PRD 债已移出现行基线，再核现行基线 `prd` pin 与账本最新 `prd.registered` 一致且与磁盘 `prd/<id>.md` 同哈希；唯一定位受需求引用的目标 AC，校验 `prd_schema._check_acceptance` + `prd_checks._check_verify`，再直接调用 `closure_model.case_and_manual_policy` 现场确认缺陷消失，报告写入 `verification` 实测依据。 | `test_each_due_debt_disposed` 杀“自造材料+双角色事件即销账”；`test_prd_same_debt_red_to_green_rejects_neighbor_and_shortcuts` 逐一杀“只修隔壁 AC”、“只删基线行”、“删掉 AC”、“改盘不注册新 PRD”四类捷径，并证 `accepted=False` 无受理链时仅 `AC-07` 变 `cleared`。 |
| `src/codist/closure_debt.py:204-235` (`_verify_run_debt`) | AC-223/c2；§2.1、§2.3 | 先从账本最新已注册 `drawings/<id>.md` 的 `(task, run)` 绑定命令与 `expect_exit`，用 `drawing_task.machine_cmd_verdict` 拒绝 `--help`/空洞命令；核实已移出现行 `RUN-DEBT.json` 且收据 `check` 与绑定命令一致；再在同一调用内跑 `closure._run_command(run, root, state)`（`finally` 清理临时目录），核 `actual_exit`、未超时、未 `self_skipped`、无隔离违规、断言未受损，向 stdout 报告输出债键、制品 pin、命令、日期、退出码与输出摘要。 | `test_vacuous_or_substituted_command_cannot_clear_run_debt` 用 `side_effect=AssertionError` 杀“原 `--help` 或处置另指必退 0 命令被执行”；用真实 `unittest` 证已注册非空洞命令在 `accepted=False` 下 `cleared` 并输出 6 要素；逐一测 `actual_exit=None`、非零、`self_skipped`、`isolation_violation` 均拒。 |
| `src/codist/closure_debt.py:237-259` (`_clearance`)、`:290-317` (`_disposition`) | AC-223/c2；§2.1、§2.4 | 区分现场清偿分支（`cleared`）与账本裁决/豁免分支（`waived`/`adjudicated`，强制 `event_seq` 唯一且进入 `used_events`）。收据与 `source` 原件仍查哈希与成功一致性；无独立逐笔现场绑定的六类债表（`layers`/`clock`/`ratchet`/`capability`/`manual`/`review`）一律逐笔 `blocked`。`adjudicated` 在同对象 `@2` 场景下经 `_live_artifact_hash` 与 `gate_adjudication.decide_debt`（含 `_gate_binding`）复核并单列保留原 finding；`waived` 经 `waive_decision` 消费已核验 `evidence.waived` + 宿主复跑 + `evidence_waiver.decide`。 | `test_accepted_receipt_rejects_failed_original_with_valid_hashes` 杀“原件失败/口径错仍清偿”；`test_disposition_enforces_gate_binding_on_code_and_artifact_hash` 从 `_disposition` 入口只改门禁码、只改制品哈希均抛 `REQ-188 裁决与原债的制品/版本/哈希或门禁码不符`，并测 `used_events` 复用拒绝；`test_verified_placeholder_is_not_independently_authorized_waiver`、`test_unregistered_waiver_fails_real_reader`、`test_registered_malformed_waiver_fails_with_ledger_schema`、`test_legacy_adjudication_cannot_become_gate_adjudication`、`test_malformed_gate_adjudication_fails_real_reader` 均绿。 |
| `src/codist/closure_debt.py:389-394` (`check`) | AC-223/c1（C-10） | 解析指定日真实 `prd check --now` 输出的 JSON block finding，原样保留真实机器码（如 `E_PRD_BASELINE_OVERDUE`）入 `report["findings"]`，不再覆盖成通用 `E_FIELD_OUT_OF_RANGE`。 | `test_prd_check_green_at_close` 直接断言 `finding["code"] == "E_PRD_BASELINE_OVERDUE"`（`subject == "prd/PRD-0001.md"`），并逐表删 `prd`/`layers`/`clock`/`ratchet` 断言 `E_FIELD_MISSING`。 |
| `src/codist/closure_debt.py:55-64` (`_frozen`)、`tests/test_m10_debt.py:611-649` (`ProductionAnchorTest`) | AC-223/c3（C-12）；§3.4 | 保持 `git --no-replace-objects show` 读取固定生产锚 `9564fd399e6f770b59c4161051bd6eb611811ca0`，缺对象绝不回退活表。 | `ProductionAnchorTest.test_production_frozen_anchor_and_real_snapshot` 不替换 `FROZEN_REV`，真实调 `_frozen(REPO_ROOT)` 锁死 SHA、`PRD-0001 rev48`、pin 哈希 `7c555eacf96c7bb36dcf2fcce81f4fd011a0bb5a2e02b7cec97b344de7453452` 与 46 条历史占位；`test_git_replace_cannot_tamper_frozen_snapshot` 用真实 `git replace` 杀“删 `--no-replace-objects`”；`test_batch_due_shift_rejected` 逐键断言 `layers`/`clock`/`capability` 报“不得顺延或批量改期”。 |
| `tests/test_m10_debt.py:279-293`、`309-352`、`519-528` | AC-223/c2、c4；§2.5、§3.6、§3.7 | 46 条历史占位逐键覆核 REQ-187 与同非法日期 `2026-02-30`；四笔急债分别测未修阻断、真修后仍因缺授权阻断、逐笔撤件/缺字段/复用/普通裁决均拒；`main()` 出口 `0`/`2` 映射与业务可达性分离。 | `test_each_due_debt_disposed` 断言全部 46 键集合精确相等；`test_four_urgent_debts_require_separate_settlement` 与 `test_four_self_asserted_extensions_with_valid_hashes_are_rejected` 证四笔真修后仍 `status=blocked`、出口 `2`；`test_main_exit_code_mapping` 杀 `main()` 恒返 `2` 且不含任何伪 M10A 全绿正例。 |
| `docs/M10A-debt-reconciliation.md:41-47` | 文档与契约对齐 | 更正 `cleared`/`waived`/`adjudicated` 说明，删除旧伪受理链描述，如实说明现场绑定与 REQ-185 / REQ-188 消费边界。 | `astra-r3-2.md` 复核通过。 |

## 2. 九条必跑自证命令与回归实测（2026-12-01，UTC-5）

解释器：`py -X utf8`（Python 3.12.9，`PYTHONPATH=src`）。

| # | 命令 | 退出码 | 关键输出 |
|---|---|---:|---|
| 1 | `py -X utf8 -m unittest tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close` | `0` | `Ran 1 test in 3.476s` / `OK`（C-10） |
| 2 | `py -X utf8 -m unittest tests.test_m10_debt.DebtClearance.test_each_due_debt_disposed` | `0` | `Ran 1 test in 5.061s` / `OK`（C-11） |
| 3 | `py -X utf8 -m unittest tests.test_m10_debt.DebtClearance.test_batch_due_shift_rejected` | `0` | `Ran 1 test in 1.211s` / `OK`（C-12） |
| 4 | `py -X utf8 -m unittest tests.test_m10_debt.DebtClearance.test_four_urgent_debts_require_separate_settlement` | `0` | `Ran 1 test in 5.446s` / `OK`（C-13） |
| 5 | `py -X utf8 -m unittest tests.test_m10_debt` | `0` | `Ran 23 tests in 34.555s` / `OK`（含 `ProductionAnchorTest` 与全部新反例） |
| 6 | `py -X utf8 -m codist.closure_debt --milestone M10A --now 2026-12-01` | `2` | `prd_check_exit: 0`，`ok: false`，`reviews/REVIEW-DEBT.json` `historical_placeholders: 46`，共 7 笔 `blocked`（详见下节） |
| 7 | `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | `0` | `pass` |
| 8 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | `arch.line_limit: 400`、`W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated`（无 block） |
| 9 | `py -X utf8 -m codist.arch headroom` | `0` | `src/codist/closure_debt.py: 428 (remaining: 2, default_remaining: 200)`、`src/codist/plan_inputs.py: 230`（写集内无负剩余） |
| 回归 | `py -X utf8 -m unittest tests.test_m10_adjudication tests.test_m10_waiver` | `0` | `Ran 15 tests in 42.313s` / `OK`（REQ-185 / REQ-188 现有真实消费者零回归） |

## 3. 2026-12-01 本仓真实只读对账逐键结论（命令 #6，退出码 `2`）

- 全局：`milestone="M10A"`、`now="2026-12-01"`、`prd_check_exit=0`、`ok=false`。
- 原表计数：`arch/clock-allowlist.json` (0→1)、`arch/layers-allowlist.json` (0→0)、`arch/ratchet.json` (46→51)、`dispatch/M1/manual.jsonl` (12→12)、`docs/capability-baseline.json` (508→508)、`docs/prd-contract-baseline.json` (53→53)、`drawings/RUN-DEBT.json` (3→3)、`reviews/REVIEW-DEBT.json` (76→81，历史占位 `46` 全部完好)。
- 逐键 `blocked` 清单（共 7 键、11 条 findings）：

| 类别 | 债键 | 状态 | 阻断原因 |
|---|---|---|---|
| 急债 | `docs/prd-contract-baseline.json#["AC-40","manual_fields"]` | `blocked` | ① 缺独立操作员授权、理由和 M10 到期目标；② 逐笔前件不齐或无效：缺逐笔处置；顺延与未提交的凭证都不算清偿 |
| 急债 | `docs/prd-contract-baseline.json#["AC-43","manual_fields"]` | `blocked` | ① 缺独立操作员授权、理由和 M10 到期目标；② 逐笔前件不齐或无效：缺逐笔处置；顺延与未提交的凭证都不算清偿 |
| 急债 | `docs/prd-contract-baseline.json#["AC-46","manual_fields"]` | `blocked` | ① 缺独立操作员授权、理由和 M10 到期目标；② 逐笔前件不齐或无效：缺逐笔处置；顺延与未提交的凭证都不算清偿 |
| 急债 | `docs/prd-contract-baseline.json#["AC-47","manual_fields"]` | `blocked` | ① 缺独立操作员授权、理由和 M10 到期目标；② 逐笔前件不齐或无效：缺逐笔处置；顺延与未提交的凭证都不算清偿 |
| 普通债 | `reviews/REVIEW-DEBT.json#["drawing","DRW-0048",1]` | `blocked` | 逐笔前件不齐或无效：缺逐笔处置；顺延与未提交的凭证都不算清偿 |
| 普通债 | `reviews/REVIEW-DEBT.json#["drawing","DRW-0049",20]` | `blocked` | 逐笔前件不齐或无效：缺逐笔处置；顺延与未提交的凭证都不算清偿 |
| 普通债 | `reviews/REVIEW-DEBT.json#["drawing","DRW-0057",1]` | `blocked` | 逐笔前件不齐或无效：缺逐笔处置；顺延与未提交的凭证都不算清偿 |

## 4. 写集行数表

| 文件 | 变更前 | 变更后 | 合同上限 | 备注 |
|---|---:|---:|---:|---|
| `src/codist/closure_debt.py` | 430 | **428** | ≤ 450（`arch check` 有效 430） | 净 -2 行，`arch headroom` `remaining: 2` |
| `tests/test_m10_debt.py` | 468 | **649** | ≤ 650 | 23 个离线用例（含 `ProductionAnchorTest`） |
| `docs/M10A-debt-reconciliation.md` | 56 | **57** | 可改 | 更新三种凭证的绑定与复核口径 |
| `src/codist/plan_inputs.py` | 230 | **230** | 不改 | 零改动 |

## 5. 口径差

1. **`closure_debt.py` 行数旧口径（400 vs 430 vs 450）**：`drawings/DRW-0057.md` T03 D-07 仍写「新建 ≤400 行」，这是 T03 r1/r2 之前的过期数字（r3 开工前实测已 430 行，主要因 T05/T14 接入 `waive_decision` 与 `gate_adjudication`）。本轮合同写明督导已登记棘轮到 450（`ledger/current.jsonl` `seq 1583`），但实测 `seq 1583` 的 `from=430 > anchor=400` 且时间戳为 `2026-12-02T03:50:24+08:00`，在 `arch_headroom.pick_allocation` 中被跳过，导致 `arch check` 与 `arch headroom` 实际仍按 `seq 1559` 的 **430 行**拦截。本轮将 `closure_debt.py` 控在 **428 行**，同时满足合同 450 上限与 `arch check` / `arch headroom` 绿门，且未删除任何校验。
2. **REQ-188 `_gate_binding` 的调用落点**：`investigation.md` 成文于 T14 之前，提及删除 `closure_debt.py:263` 整行；T14 落地后已将 `check_debt_binding` 集中到 `gate_adjudication.decide_debt` 作为单一权威，`closure_debt.py` 保留 `_gate_binding = gate_adjudication.check_debt_binding` 别名并在 `_disposition` 调用 `gate_adjudication.decide_debt`。本轮新增的 `test_disposition_enforces_gate_binding_on_code_and_artifact_hash` 直接从 `_disposition` 入口打错门禁码/错制品哈希，删除 `closure_debt.py` 对 `decide_debt` 的调用或删除 `gate_adjudication.py:132` 的 `check_debt_binding` 均必红。

## 6. 未做的事与可交付边界

- **四笔急债操作员签发事件契约**：账本尚无绑定单笔急债 ID、冻结行哈希、理由及 M10 目标的正式授权事件契约；`_authorization()` 保持 fail-closed，四笔急债即使真实修复 PRD，其最终 `status` 仍为 `blocked`、M10A 整次对账总出口仍为 `2`。
- **六类非 PRD/非 `run_debt` 债表的现场清偿**：`layers`/`clock`/`ratchet`/`capability`/`manual`/`review` 尚无独立的逐笔非空洞只读现场检查映射（带 allowlist 的全局 ARCH 绿不能替单条例外销账），其 `cleared` 逐笔 `blocked`。
- **三种凭证核验现状**：
  - `cleared`：PRD 契约债与已注册非空洞 `run_debt` 命令已验证真实正向现场核验及全套变异反例；
  - `waived`（REQ-185）与 `adjudicated`（REQ-188）：`closure_debt.py` 已接入真实消费路径（`waive_decision` → `closure.run_waiver_rerun` + `evidence_waiver.decide`；`_disposition` → `_live_artifact_hash` + `gate_adjudication.decide_debt`），其完整端到端正例由 `tests.test_m10_waiver` 与 `tests.test_m10_adjudication` 覆盖（本轮回归 15/15 绿）；`tests/test_m10_debt.py` 仅保留拒绝反例，不以 mock 账本构造三态全绿。
- **未执行操作**：未写 `docs/closure/debt-dispositions/M10A.json`、未修改任何债表/账本/PRD/图纸/ARCH、未执行 Git 暂存或提交。
