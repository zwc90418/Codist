STATUS: blocked

# DRW-0057 rev9 / T07 施工阻塞回执（`propose(repair)`）

**结论：`propose(repair)`。T07 前置阻塞，零源码改动、未新建测试、未写 `report.md`、不可受理。**

开工前逐项核对 `drawings/DRW-0057.rev9.json`（T07 `D-27`–`D-30`、`X-26`–`X-30`、`must_not`、`done_when`）、`drawings/DRW-0057.md:3947-3953`、`prd/PRD-0001.md:2323,6527`（REQ-188 / AC-214）以及写集内三份生产文件与必跑回归测试后，确认当前写集与零净增行数上限下存在**四处不可绕过的硬冲突**。按合同 §4 停止线与图纸 `must_not`（「新接线需要额外写权时停止并报告精确文件和缺口，不能假绿或借 T06 写集施工」「两条生产文件净增为 0 放不下 → 停手报精确缺口」「越到写集外的文件 → 一律停手」），本班零改动即停并上交精确缺口清单。

---

## 1. 阻塞项清单（卡在哪个对象的哪条规则）

### 阻塞 A（写集缺真实消费路径）：注册、关图、收口与升级简报均无 `@2` 接线且全部在写集外

- **卡在规则**：
  - `drawings/DRW-0057.rev9.json` T07 `X-26`（AC-214/c1）与合同 §2.4：「**注册、关图、收口均须跑真实消费路径，不能用债务夹具代证；未授权接线则本用例不算交付。**」
  - `X-27`（AC-214/c2）：「原裁决仍可审计，但在**全部声明的消费路径**失效。」
  - `done_when.fail`：「五例任一未验证，或**真实注册/关图/收口没有共用裁决判定**。」
  - `drawings/DRW-0057.md:3947,3951` 已提前登记该未闭口缺口：「当前缺的门禁裁决接线：M10A 内、T07 派工前由督导确认精确增量写权；在获准前不能把本稿的结构通过当整条 AC 已可施工。」
- **代码实测缺口（写集外文件零处消费 `finding.adjudicated@2`）**：

| 真实消费面 | 对象（路径与行号） | 现行状态 | 写集 / 行数余量 |
|---|---|---|---|
| 图纸注册与关图 | `src/codist/drawing.py:312-410, 1194-1260` | 仅接通 `evidence_waiver`，零处消费 `finding.adjudicated@2`（`prd_registration.py` / `arch_register.py` / `milestones.py` 亦零处） | **不在 T07 写集**（合同 §1 明禁修改）；1676 行，headroom 剩 4 |
| 里程碑收口与报告摘要 | `src/codist/closure.py:1099-1172`、`src/codist/closure_model.py` | 仅接通 `evidence_waiver.apply_milestone_waivers`，零处消费 `finding.adjudicated@2`，报告/digest 无裁决单列栏位 | **均不在 T07 写集**（合同 §1 明禁修改 `closure.py`）；`closure.py` 1497 行（剩 3）、`closure_model.py` 930 行（剩 **0**） |
| 升级简报（同码第 3 次 `gate_wrong`） | `src/codist/supervisor_brief.py:50, 171-223` | `_DECISION_EVENTS` 仅逐条摘录理由，无同码 3 次 `gate_wrong` 升级汇总消费 | **不在 T07 写集**；400 行，headroom 剩 **0** |

写集内唯一消费者 `src/codist/closure_debt.py` 仅是 M10A 到期债前置对账（`_disposition`），不能代替真实注册、关图与通用收口；按 `must_not` 不得以债务夹具或纯投影假绿交差。

---

### 阻塞 B（契约口径冲突 + 写集外必跑回归冲突）

1. **`finding.adjudicated@2` 字段口径在 PRD 与施工合同间不一致，且与写集外 `tests/test_m10_debt.py:381-390` 冲突**：
   - `prd/PRD-0001.md:6528`（AC-214）与 `drawings/DRW-0057.md:3940` 定义 `@2` 必填为 6 键：`schema="finding.adjudicated@2"`、`source="gate"`、`code`、`ruling`、`reason`、`artifact{kind,id,rev,hash}`；`src/codist/closure_debt.py:298-303` 也按 `schema`/`source`/`ruling` 消费。
   - 施工合同 §2.1 另要求 `@2` 绑定：`finding_hash`、`capability_ref`、`verdict`（与 `ruling` 键名不同）、以及**原 finding 原文**。
   - 若按 **PRD AC-214 字面 6 必填键**登记 `@2`，则必跑回归 `tests/test_m10_debt.py:381-390`（`test_unregistered_gate_adjudication_fails_real_reader`，**不在 T07 写集**）**数学必红**：该用例写入的恰是这 6 个键并断言真实读者报 `closure_debt` + `"缺必填键"`（与 T06 阻塞时 `tests/test_m10_debt.py:403` 的历史占位负例成对；T06 修复已改 `:406` 为 `evidence.unknown_waiver`，`:381` 尚未同步）。
   - 若按合同 §2.1 增加 `finding_hash` / `capability_ref` / `verdict` / 原文，则与 PRD AC-214 字面必填面及 `closure_debt.py:302` 的 `ruling` 字段口径冲突；同时需明确操作员授权是复用 `grant.recorded` 新增 `scope.kind`（如 `gate_adjudication@1`，需扩 `ledger_shapes.GRANT_SCOPE_FIELDS`）还是仅校验 `capability_ref` 字符串。
2. **必跑回归 `tests/test_review_debt.py:60` 在零修改基线上已失败（写集外）**：
   - 合同 §3 第 6 项要求 `{python} -m unittest tests.test_m10_debt tests.test_review_debt tests.test_event_payload_shapes` 退出 0。
   - 零修改实测 `tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing` 失败：`AssertionError: 81 != 76`（`reviews/REVIEW-DEBT.json` 现有 81 条，`tests/support.py:64` 钉死 `EXPECTED_DEBT_TOTAL = 76`）。`tests/support.py` 与 `tests/test_review_debt.py` 均不在 T07 写集。

---

### 阻塞 C（三份生产文件均为净增 0 行上限，无法靠等价替换放下全部逻辑）

实测行数以 `len(read_text().splitlines())`（含空行，与 `codist.arch headroom` 一致）为准：

| 文件 | 实测行数 | 合同 §1 上限 | 合同净余量 | `arch headroom` 剩余 | 预计净需新增行数及无法等价替换的原因 |
|---|---:|---:|---:|---:|---|
| `src/codist/ledger_shapes.py` | 597 | ≤ 597 | **0** | +23（配额 620） | 预计净需 **+45 至 +65 行**：`@2` 形状显式分流、字段深校验、不可裁决闭集按底层类别映射（账本/CAS、制品哈希绑定含 `E_PRD_HASH_MISMATCH`、认证与 capability 含 `E_CAPABILITY`、REQ-178 四禁区及别名拦截）与 `grant.recorded` scope 变体。全文件均为紧致 `SHAPES` 表与字段规则，无可删冗余，不能在不删既有校验或挤成单行的前提下等价腾出 45+ 行。 |
| `src/codist/closure_debt.py` | 430 | ≤ 430 | **0** | **0** | 预计净需 **+35 至 +55 行**：现有 `adjudicated` 分支仅 11 行（`:293-303`），补齐操作员授权核验（查已核验授权事件/到期/吊销/对象绑定）、同制品同哈希同码解除目标 finding、报告单列原 finding 原文与可重放裁决副作用（不改债表、不追加事件）后，无法在 0 行净增内实现。 |
| `src/codist/review_debt.py` | 1985 | ≤ 1985 | **0** | **0** | 预计净需 **+50 至 +70 行**：`_ledger_fids`（`:1336`）排除 `@2` 仅需 ~2 行，但新增可复核、可重算的 `gate_wrong` 逐笔门禁待办（含明确 owner 与到期日）、同码第 3 次升级简报投影、`review_wrong` rubric 校准投影及重复回放幂等去重，无法在 0 行净增内实现；且把通用门禁裁决逻辑塞入 `review_debt.py` 违背 R3/R4（单一权威）与 R16（共同变更理由）。 |

---

### 阻塞 D（需同步拍板的两项接缝细节，防二次返工）

1. **`finding.adjudicated` 形状拒绝码**：`src/codist/ledger_core.py:427` 与 `tests/test_event_payload_shapes.py:390` 当前仅对 `drawing.activated` 与 `evidence.waived` 返回 `E_LEDGER_SCHEMA`，其余（含 `finding.adjudicated`）返回 `E_SEGMENT_TAMPERED`。请明确 `@2` 形状/不可裁决拒绝是沿用 `E_SEGMENT_TAMPERED` 还是改报 `E_LEDGER_SCHEMA`（若改码须同步授权 `ledger_core.py` 与 `tests/test_event_payload_shapes.py`）。
2. **生产写入路径**：`drawings/DRW-0057.md:3952` 已记明 `supervisor_authority.py:371,381` 现仅产出 v1 评审裁决；请明确本轮是否沿用 `Ledger.append("finding.adjudicated", actor={"role":"reviewer",...}, ...)` 落账，还是另行授权生产写入入口。

---

## 2. 基线自证命令与退出码（零修改状态实跑）

以下均以 `PYTHONPATH=src`、`py -X utf8`（Python 3.12）在零修改工作树实跑：

| # | 检查项 | 命令 | 退出码 | 实测尾部输出 |
|---|---|---|---:|---|
| 1 | 合同 §3 第 6 项完整回归 | `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_debt tests.test_review_debt tests.test_event_payload_shapes` | `1` | `FAIL: test_real_debt_enumerates_every_drawing ... AssertionError: 81 != 76`；`Ran 52 tests in 24.556s — FAILED (failures=1)` |
| 2 | 拆测 `test_m10_debt` + `test_event_payload_shapes` | `PYTHONPATH=src py -X utf8 -m unittest tests.test_m10_debt tests.test_event_payload_shapes` | `0` | `Ran 41 tests in 26.146s — OK`（实证 `:385` 输出 `E_SEGMENT_TAMPERED: current.jsonl seq=3: finding.adjudicated payload 形状不合（E_PAYLOAD_SCHEMA）：缺必填键 ['fid', 'verdict']；出现未登记键 ['artifact', 'code', 'ruling', 'schema', 'source']`） |
| 3 | 拆测 `test_review_debt` | `PYTHONPATH=src py -X utf8 -m unittest tests.test_review_debt` | `1` | `AssertionError: 81 != 76`；`Ran 11 tests in 0.417s — FAILED (failures=1)` |
| 4 | 图纸检查（合同 §3 第 7 项） | `PYTHONPATH=src py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` | `0` | `pass` |
| 5 | 架构检查（合同 §3 第 8 项） | `PYTHONPATH=src py -X utf8 -m codist.arch check arch/ARCH-0001.md` | `0` | `arch.line_limit: 400` / `W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准` |
| 6 | 行数余量（合同 §3 第 9 项） | `PYTHONPATH=src py -X utf8 -m codist.arch headroom` | `0` | `ledger_shapes.py: 597 (remaining: 23)`、`closure_debt.py: 430 (remaining: 0)`、`review_debt.py: 1985 (remaining: 0)`、`drawing.py: 1676 (remaining: 4)`、`closure.py: 1497 (remaining: 3)`、`closure_model.py: 930 (remaining: 0)`、`supervisor_brief.py: 400 (remaining: 0)` |
| 7 | AC-214 C-26…C-30 | （未执行） | — | `tests/test_m10_adjudication.py` 尚未创建，无退出码 |

---

## 3. 行数表（本班零改动，前后逐字一致）

| 文件 | 本班前 | 本班后 | 净变化 | 合同上限 | `arch headroom` 剩余 |
|---|---:|---:|---:|---:|---:|
| `src/codist/ledger_shapes.py` | 597 | 597 | 0 | ≤ 597 | 23 |
| `src/codist/closure_debt.py` | 430 | 430 | 0 | ≤ 430 | 0 |
| `src/codist/review_debt.py` | 1985 | 1985 | 0 | ≤ 1985 | 0 |
| `tests/test_m10_adjudication.py` | 0 | 0（未创建） | 0 | ≤ 1200 | 不计 |

---

## 4. 评审状态与未做的事

- **独立评审**：未运行（本班前置阻塞、零代码修改且无 C-26…C-30 产物可送审；P0/P1/P2 **未评定**，不是零；未生成 `review-task-r1.md`、`astra-r1.md` 或 `report.md`）。
- **未做的事**：未修改任何生产代码或测试文件；未触碰 `ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/` 或任何未授权文件；未执行 Git 写操作。

---

## 5. 给督导的可执行下一步建议（`propose(repair)`）

建议督导参照 T06 落地方案（`evidence_waiver.py`）对 `DRW-0057` 补批改版或新增承接任务后再派工：

1. **新建纯 domain 单一权威模块 `src/codist/gate_adjudication.py`（≤ 400 行，记 `arch.module.provisional` 挂 `domain` 层）**：集中承担 `@2` 形状深校验、不可裁决闭集按底层类别判定、同对象操作员授权 + 同哈希 + 同码验证、原 finding 原文单列折叠、以及可重放的 `gate_wrong` 待办 / 同码第 3 次升级 / `review_wrong` rubric 校准投影。
2. **补齐真实消费路径写权与精确棘轮额度（`ratchet.allocated`）**：
   - 已有 3 个写集文件：`src/codist/ledger_shapes.py`（已有 +23 余量，只需把合同上限从 597 放宽至配额内）、`src/codist/closure_debt.py`（现剩 0，申请薄接线额度 ~15 行）、`src/codist/review_debt.py`（现剩 0，申请薄接线额度 ~15 行）；
   - 新增真实消费接线写权：`src/codist/drawing.py`（注册 `check_file` 与关图 `close_drawing`，现剩 4，建议补至 +25）、`src/codist/closure.py`（里程碑收口 `_collect_fixed`/`_public`，现剩 3，建议补至 +20）、`src/codist/closure_model.py`（单列裁决栏位与 digest，现剩 0，建议补 +20）、`src/codist/supervisor_brief.py`（同码第 3 次 `gate_wrong` 升级简报，现剩 0，建议补 +20）。
3. **统一 `@2` 字段与授权契约**：
   - 拍板 `@2` 必填字段是否严格对齐 `PRD AC-214`（`schema`/`source`/`code`/`ruling`/`reason`/`artifact{kind,id,rev,hash}`）并补充可选/必填的 `finding_hash` / `authorization_seq`（或 `capability_ref`） / `finding` 原文，以及是否统一使用 `ruling`（不用 `verdict`）；
   - 拍板操作员授权是复用 `grant.recorded`（新增 `scope.kind="gate_adjudication@1"`）还是仅 `capability_ref`；
   - 拍板 `@2` 形状拒绝码（沿用 `E_SEGMENT_TAMPERED` 或改 `E_LEDGER_SCHEMA`）。
4. **同步两条写集外回归测试**：
   - 授权更新 `tests/test_m10_debt.py:381-390`（`test_unregistered_gate_adjudication_fails_real_reader`），使其像 `:406` 的 `evidence.unknown_waiver` 一样测未登记形状/缺键，避免与注册 `@2` 互斥；
   - 先同步或单列处理基线已红的 `tests/support.py:64`（`EXPECTED_DEBT_TOTAL = 76` vs 现行 `reviews/REVIEW-DEBT.json` 81 条），确保回归命令 `tests.test_review_debt` 有可成立的基线。
