# DRW-0057 / T03 r3 施工合同：AC-223 到期债逐条对账（完整版）——先绑定，再执行

你是本仓施工 worker。本轮只做 **AC-223 的四条判据**（C-10…C-13），不碰 PRD/图纸/ARCH/账本，不 Git。
这是第三次返工：**不要再加测试、不要再放宽断言**，把"提交者能造出一套自洽材料"换成"对账进程自己跑有权威来源的只读判据"。

## 0. 先读（按顺序，逐条照做）

1. `dispatch/DRW-0057/T03/investigation.md` —— **`R3-SCOPE` 与 `MUTATION-TESTS` 两节就是本轮的施工清单**，逐条落到代码与测试。
2. `dispatch/DRW-0057/T03/astra-r2.md` 与 `report-r2.md` —— 上一轮 fail 的原文与它自报的交付（含"把总绿断言改成总出口 2"那处倒退）。
3. 现行实现：`src/codist/closure_debt.py`（430 行；`_clearance`/`_receipt`/`_disposition`/`_reconcile`/`_gate_binding`）、`src/codist/plan_inputs.py`（230 行，**不改**）、`src/codist/closure.py` 的 `_run_command`/`_run_cases`（真正的子进程边界在 `closure.py:753` 附近）、`tests/test_m10_debt.py`。
4. 已落地的两类凭证（本轮**消费**，不修改）：
   - REQ-185 性质豁免：`src/codist/evidence_waiver.py` 的 `decide()` + `evidence.waived` 事件形状；
   - REQ-188 gate 裁决：`finding.adjudicated@2`（`src/codist/ledger_shapes.py`）与 **T14** 的消费路径（`src/codist/gate_adjudication.py` + `dispatch/DRW-0057/T14/`；复审 `astra-final.md`）。T07 因写集不足零改动报阻塞，AC-214 的施工与写权在 T14。
   合法 `review.waived` **不是**性质豁免；旧版 `finding.adjudicated` **不是** gate 裁决。

## 1. 写集与行数

| 文件 | 现状 | 上限 |
|---|---:|---:|
| `src/codist/closure_debt.py` | 430 | **≤ 450（净增 ≤ 20）** |
| `tests/test_m10_debt.py` | 468 | ≤ 650 |
| `docs/M10A-debt-reconciliation.md` | 现有 | 可改 |
| `src/codist/plan_inputs.py` | 230 | **不改** |

图纸里 `closure_debt`「不超 400 行」是 T03 r1/r2 之前的旧口径（实测已 430）。督导已为它登记一笔棘轮额度到 **450**（账本 `ratchet.allocated`，M10A 常设授权），所以本轮上限是 450；在回执 §口径差 里点名这条过期数字——不要为了凑 400 删校验。

**不许动**：`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/closure/**`（含 dispositions）、`src/codist/evidence_waiver.py`、`src/codist/waiver_*.py`、`src/codist/closure.py`、其它测试、任何码表（要新码就停手上呈）。

## 2. 实现要求（investigation 的 R3-SCOPE 逐条）

### 2.1 先绑定，再执行

对每一笔到期债，先从**冻结债键 + 当前受核制品的版本/哈希 + 原规则**确定"查谁、查什么"；**不得**从处置 JSON 里取可执行命令、期望值或检查对象。索引、行哈希、收据原件仍查（缺件/串件/原件与实测矛盾仍拒），但**收据是待核主张，不是判决**。

### 2.2 PRD 契约债的现场复核（本版唯一可交付的正例）

- 保留 `closure_debt.py` 里指定日的真实 `prd check`。
- 对一笔 `manual_fields`：在与有效注册 pin 相符的**同一份** PRD 中唯一定位该 AC，确认它仍有合法验收形态，**直接调用既有只读规则**（`closure_model` 里 `prd_contract_baseline` 那条，investigation 指到 `closure_model.py:659`），核该缺陷确已消失、现行基线也不再豁免这笔。
- AC 消失、只修了隔壁 AC、只删基线行，一律不算成功。
- **不许**拿全局 `prd_check_exit=0` 代替：`prd_contract_baseline.py:178` 会把命中存量基线的 finding 降级。

### 2.3 逐笔命令判据

- 对已有逐笔、非空洞、已钉版本的命令判据，在同一调用内消费 `closure._run_command(run, root, state)` 的**内存返回值**（第三个参数是运行状态，不是 `env`）。
- 必须核：真实 `actual_exit`、未超时、未 `self_skipped`、无隔离违规，并核该命令自己定义的逐笔断言。
- 把 **债键、制品 pin、命令、日期、退出码、输出摘要**写进 stdout 报告。
- 没有这种映射就**逐笔 `blocked`**。反例：`drawings/RUN-DEBT.json` 里 `closure --help` 那笔，重跑得 0 不能清偿；带 allowlist 的 ARCH 总绿不能替某条例外销账。

### 2.4 三种合规凭证（本轮必须都能判）

| 凭证 | 消费方式 |
|---|---|
| `cleared` | §2.2/§2.3 的现场复核成功 |
| `waived`（REQ-185） | 消费核验过的 `evidence.waived` + 操作员授权；拒绝未绑定哈希、越四禁区、无独立性质评审的豁免 |
| `adjudicated`（REQ-188） | 消费 `finding.adjudicated@2`：同制品同哈希同码，原 finding 保留，`_gate_binding` 绑定复核 |

三者都不是"提交者写一份 JSON 就算"。账本事件必须真实存在、`seq` 唯一、不得复用（`used_events`）。

### 2.5 四笔急债

`AC-40/AC-43/AC-46/AC-47` 各要独立授权 + 逐笔结算；只有顺延或普通裁决即拒。**即使四笔都测得真实修复，四笔的最终状态在合法授权接通前仍必须阻断**——不许把 `2` 改成 `0` 换绿。

## 3. 测试要求（MUTATION-TESTS 逐条，杀死对应变异）

1. **自造材料不销账**：保留 `tests/test_m10_debt.py:181` 的造假能力，但用作反例——哈希全对、两个角色事件齐备、目标缺陷仍在 → 该键 `blocked`、总出口 `2`。
2. **同一笔真红→真绿**：固定债键与判据；只修隔壁 AC 时本笔仍红；真实修复目标 AC + 更新合法 pin + 撤下该例外后，**仅该笔**变 `cleared`，报告带本次实测依据。
3. **空洞命令不销账**：原债为 `--help`，或处置另指一个必退 0 的命令 → 本笔缺有效检查绑定，后者不被执行；另测 `actual_exit=None`、非零、`self_skipped`、隔离违规均拒。
4. **锁生产锚、不替换常量**：独立用例断言 `FROZEN_REV` 等于题定完整 SHA，真实调用 `_frozen`；断言冻结 PRD 为 `PRD-0001 rev48`、pin 哈希 `7c555eacf96c7bb36dcf2fcce81f4fd011a0bb5a2e02b7cec97b344de7453452`、历史占位 46；临时仓给冻结提交设内容不同的 Git replace 仍须读出原内容（杀"删掉 `--no-replace-objects`"）；保留"对象缺失但活表齐全仍拒"的反例。
5. **从处置入口打 `_gate_binding`**：内存事件为候选 `@2` 形状、首次使用、同对象同版、`gate_wrong`、证据文件自身哈希正确；只改门禁码、再只改制品哈希，两次均须抛**该绑定不符**；删掉 `closure_debt.py:263` 整行必须红。
6. **出口映射与业务可达性分开测**：`main()` 给已算好的合法报告（`prd_check_exit=0, findings=[], ok=true`）→ 返回 `0`；阻断报告 → `2`。**今天不该存在**"四笔合法授权齐备、整次 M10A 对账返回 0"的伪端到端正例，也不许用 mock 账本造三态全绿。
7. **不给无关红项遮挡**：`tests/test_m10_debt.py:259` 的临时冻结行与活表行含同一非法日期，断言**该占位键的日期错误**；保留八个普通键、四个急债键、逐笔撤件、真实缺账/缺历史基准反例，断言**具体债键及原因**而非只断言总红。
8. 时区纪律：日期断言一律显式带偏移，不用 `date.today()`；夹具今天用注入的 `today`（本机 UTC-5）。

## 4. 必须自证（命令 + 退出码 + 关键输出贴进 report）

1. `{python} -m unittest tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close` → 0（C-10）
2. `{python} -m unittest tests.test_m10_debt.DebtClearance.test_each_due_debt_disposed` → 0（C-11）
3. `{python} -m unittest tests.test_m10_debt.DebtClearance.test_batch_due_shift_rejected` → 0（C-12）
4. `{python} -m unittest tests.test_m10_debt.DebtClearance.test_four_urgent_debts_require_separate_settlement` → 0（C-13）
5. `{python} -m unittest tests.test_m10_debt` → 0（整类，含新反例）
6. `py -X utf8 -m codist.closure_debt --milestone M10A --now <当天> `（只读对账）→ 贴真实退出码与逐键结论；**今天预期是 2**（缺 dispositions 与四笔急债授权），把每笔 `blocked` 的键与原因贴全。
7. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
8. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
9. `py -X utf8 -m codist.arch headroom` → 写集内文件不得负剩余

## 5. 停止线

- 现场复核需要新增依赖、新码、或拆写集 → `propose(repair)` + `blocked.md` 上呈，**不许**放宽断言或改 PRD。
- 需要改 `closure.py`/`evidence_waiver.py`/图纸/账本 → 停手。
- 三条凭证里有任何一类判不了 → 回执必须写"该类别只能识别并拒绝、未验证任何合法凭证"，**不许**把它写成已完成。
- 其余不许停：红了就改实现或夹具（造假不算通过），直到 C-10…C-13 全绿再写回执。

## 6. 评审与回执

- 写 `dispatch/DRW-0057/T03/review-task-r3.md`（只读、不跑测试套件、逐条列 AC-223 四例 + "凭证是真核过还是自证"），自己发起评审：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T03/review-task-r3.md --out dispatch/DRW-0057/T03/astra-r3.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前只写 `blocked.md` 的 `STATUS: blocked`；P0/P1 修完再复审。
- 回执 `dispatch/DRW-0057/T03/report-r3.md`：首行 `STATUS: done`；逐条写"改在哪 → 为什么满足 AC-223/cN → 哪条反例杀死哪个变异"；贴九条命令、逐键对账结论、行数表、口径差（400 vs 430）、未做的事。
