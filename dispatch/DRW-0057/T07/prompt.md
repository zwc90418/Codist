# DRW-0057 / T07 施工合同：同哈希门禁裁决（AC-214）—— 让"门错了"可被裁决，但只在同一个哈希上

你是本仓施工 worker。本轮只做 **AC-214 同哈希门禁裁决契约**，不碰 PRD/图纸/ARCH/账本，不 Git。
这是一张 `build` 任务：新形状 `finding.adjudicated@2` + 真实消费路径 + 5 条离线用例，三样缺一不算交付。

## 0. 先读

1. `drawings/DRW-0057.rev9.json` 里 `T07` 的 `deliverables`（D-27/D-28/D-29/D-30）、`must_not`、`steps`——本轮验收原文。
2. PRD 中 **AC-214** 与 **REQ-188** 原文（`prd/PRD-0001.md`；先定位 AC-214 的五条判据）。
3. `dispatch/DRW-0057/T03/investigation.md` 的「从处置入口打 `_gate_binding`」小节：T03 调查员已经指认 `closure_debt._disposition` 的 `_gate_binding` 是消费者边界，且给出了"只改门禁码 / 只改制品哈希 两次都必须红"的反例口径。直接沿用，不要重新发明。
4. 现有实现：`src/codist/ledger_shapes.py`（事件形状表，约 217 行处的 `finding.adjudicated` v1）、`src/codist/closure_debt.py`（430 行，`_disposition` 与 `_gate_binding`）、`src/codist/review_debt.py`（1985 行，1336 附近是 v1 fid/争议消费者）、`tests/test_m10_debt.py`（现有对账用例，必须继续绿）、`tests/test_review_debt.py` 与 `tests/test_event_payload_shapes.py`（v1 形状回归）。

## 1. 写集与行数上限（硬）

| 文件 | 当前 | 上限 |
|---|---:|---:|
| `src/codist/ledger_shapes.py` | 597 | ≤ 597（**净增 0**） |
| `src/codist/closure_debt.py` | 430 | ≤ 430（**净增 0**，已在剩余 0） |
| `src/codist/review_debt.py` | 1985 | ≤ 1985（**净增 0**，已在剩余 0） |
| `tests/test_m10_adjudication.py` | 新建 | ≤ 1200 |

**不许动**：`ledger/`、`prd/`、`drawings/`、`arch/`、`reviews/`、`docs/`、`src/codist/codes.py`、`src/codist/drawing_codes.py`、`src/codist/closure.py`、`src/codist/drawing.py`、`src/codist/waiver_*.py`、`tests/test_m10_waiver.py`、以及任何未列出的测试。需要新的拒绝码就 **停手** 在 `blocked.md` 上呈——码表不在你的写集里，自己加码会让 `E_REJECT_CODE_UNKNOWN` 把整轮打红。

三条生产文件都在剩余 0 的棘轮上限上：**只能用等价替换腾地方，不许净增**。替换时优先复用本文件里已有的私有函数；不许为了省行把校验写成一行、不许删既有校验、不许把异常吞成 `None`。

## 2. 要做的事（对应 D-27/D-28/D-29/D-30）

### 2.1 新形状 `finding.adjudicated@2`（D-27，`ledger_shapes.py`）

- 同一事件类型 `finding.adjudicated` **按 `payload.schema` 显式分流**：`@1`（现有 v1，`fid` 那条）与 `@2` 各自一套深形状；**不得改变 v1 合法集合**（多一个必填、少一个可选都不行）。
- `@2` 必须绑定：制品 `kind/id/rev/hash`、门禁码、原 finding 的 `finding_hash`、操作员授权 `capability_ref`、裁决者 `verdict`、以及原 finding 原文（保留，不改写）。
- `@2` 必须能表达 REQ-178 四禁区的**不可裁决**闭集：账本连续性/哈希/写入 CAS、制品哈希绑定（含 `E_PRD_HASH_MISMATCH`）、认证与 capability（含 `E_CAPABILITY`）、四禁区本身。这些码在 `@2` 里一律拒绝——**按底层类别判，不按文案判**。
- 只用已登记的码（`E_FIELD_MISSING`、`E_FIELD_OUT_OF_RANGE`、`E_LEDGER_SCHEMA`、`E_CAPABILITY`、`E_PRD_HASH_MISMATCH`、`E_FIELD_UNKNOWN` 等）；不允许新码。

### 2.2 真实消费点（D-28，`closure_debt.py`）

- 在 `_disposition` 里区分"需要账本裁决的分支"与"现场清偿分支"；`@2` 裁决只在**同制品同哈希同码**且授权有效时，解除**目标 finding** 的阻断，并把原 finding 原文单列进报告。
- **裁决不能销量任何东西**：可重放的裁决副作用（待办/升级/校准投影）只进报告，不改债表、不追加事实事件。
- 过期或哈希漂移的裁决在**全部声明的消费路径**（对账、关图、收口）失效；对账单里"有旧裁决"不能放行——沿用现有的 `E_FIELD_MISSING` 阻断口径，保留原债。
- 保持现有 `cleared`/`adjudicated`/`waived` 分支语义与 `tests/test_m10_debt.py` 全绿；T07 不改 `closure_debt` 的既有拒绝路径。

### 2.3 v1 消费者与校准投影（D-29，`review_debt.py`）

- 保持 v1 `fid`/`verdict`/`reason` 集合语义不变；`@2` 分支显式分流。
- `gate_wrong` → 逐笔门禁待办（owner + 到期日都必须明确），同码第三次进入升级简报；`review_wrong` → 只进 rubric 校准投影（可复核、可重算）；重复回放不重计、不再造事实事件。
- 无 `fid` 的 `@2` 不得污染旧争议索引。

### 2.4 五条用例（D-30，`tests/test_m10_adjudication.py`，类名 `Adjudication`）

逐条与图纸 `expected` 对齐（`X-26`…`X-30`）：

1. `AC-214/c1 test_adjudication_unblocks_same_hash`：验证操作员授权与 `gate @2` 形状，只有同制品同哈希同码裁决能解除目标 finding 的阻断并单列其原文。**注册、关图、收口均须跑真实消费路径，不能用债务夹具代证**；未授权接线则本用例不算交付。
2. `AC-214/c2 test_adjudication_bound_to_hash`：原裁决仍可审计，但在全部声明的消费路径失效；到期债对账单有旧裁决不能放行，以 `E_FIELD_MISSING` 返回阻断且保留原债。
3. `AC-214/c3 test_unadjudicable_codes_rejected`：账本连续性/哈希/写入 CAS、制品哈希绑定（含 `E_PRD_HASH_MISMATCH`）、认证与 capability（含 `E_CAPABILITY`）、REQ-178 四禁区一律拒绝；按底层类别判，换码、改文案、伪造 `fid` 均不绕过。
4. `AC-214/c4 test_gate_wrong_creates_todo`：`gate_wrong` 逐笔生成 owner 和到期日均明确的门禁待办，同码第三次进入升级简报；`review_wrong` 只入 rubric 校准；重复回放不重计，不再造事实事件。
5. `AC-214/c5 test_legacy_events_still_valid`：旧 `fid`/`verdict`/`reason`、评审消费者和 `ledger verify --full` 结果不变；新形状仅在 `schema=finding.adjudicated@2` 显式分流，无 `fid` 不污染旧争议索引。

夹具纪律（前几轮的坑，别再踩）：**真实写入只能落在临时根**；`ledger` 路径必须是临时目录；不要读真实 `ledger/current.jsonl` 做写入夹具；用例必须能在本机 UTC-5 与任意时区下同时成立（日期断言一律显式带偏移，不要用 `date.today()`）。

## 3. 必须自证（命令 + 退出码 + 关键输出贴进 report）

1. `{python} -m unittest tests.test_m10_adjudication.Adjudication.test_adjudication_unblocks_same_hash` → 0（C-26）
2. `{python} -m unittest tests.test_m10_adjudication.Adjudication.test_adjudication_bound_to_hash` → 0（C-27）
3. `{python} -m unittest tests.test_m10_adjudication.Adjudication.test_unadjudicable_codes_rejected` → 0（C-28）
4. `{python} -m unittest tests.test_m10_adjudication.Adjudication.test_gate_wrong_creates_todo` → 0（C-29）
5. `{python} -m unittest tests.test_m10_adjudication.Adjudication.test_legacy_events_still_valid` → 0（C-30）
6. 回归：`{python} -m unittest tests.test_m10_debt tests.test_review_debt tests.test_event_payload_shapes` → 0
7. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
8. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
9. `py -X utf8 -m codist.arch headroom` → 第 1 节四个文件都不得出现负剩余

每条命令都把退出码和尾部输出贴进 `report.md`；不许写"应该通过"。

## 4. 停止线

- AC-214 字面与现行契约冲突（例如要求 v1 改语义、要求新拒绝码、要求改 PRD/AC 判据）→ `propose(repair)` + `blocked.md` 上呈，**不许自己改判据**。
- 两条生产文件净增为 0 放不下 → 停手报精确缺口（哪个文件、缺几行、为什么无法等价替换），**不许**申请拆分时顺手删校验。
- 越到写集外的文件（尤其 `codes.py`、图纸、ARCH、其它测试）→ 一律停手。
- 其余不许停：用例红了就修实现或用例夹具（夹具造假不算通过），直到五条全绿再写回执。

## 5. 评审与回执

- 写 `dispatch/DRW-0057/T07/review-task-r1.md`（只读、不跑测试套件、逐条列 AC-214 五条与"消费者是否真跑"），自己发起评审：
  `py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T07/review-task-r1.md --out dispatch/DRW-0057/T07/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `verdict: pass` 之前状态只能写 `STATUS: blocked`（写进 `blocked.md`，不要提前建 `report.md`）；P0/P1 修完再复审到 pass。
- 回执 `dispatch/DRW-0057/T07/report.md`：首行 `STATUS: done`；逐条写"改在哪 → 为什么满足 AC-214/cN → 哪条反例杀死哪个变异"；贴九条命令、行数表、未做的事、评审轮次与计数。
