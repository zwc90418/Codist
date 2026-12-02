# DRW-0057 / T06 施工合同：AC-211 性质豁免（`evidence.waived`）

**本班职责**：只做 `drawings/DRW-0057.md`（rev4）的 **T06**，把 AC-211 的 6 个 case 做成可重跑的离线用例并接通真实消费者。做完写 `dispatch/DRW-0057/T06/report.md`。不改图纸、不写账本、不注册、不动真实 `ledger/`。

**为什么现在做**：M10A 的 AC-223（债务处置）依赖 `evidence.waived` 与 `finding.adjudicated@2` 两类证据可判；REQ-185/REQ-188 已在 plan rev37 前移进 M10A。豁免这条链现在在代码里是**明文硬拒**的：`src/codist/closure_debt.py:253` 的 `waived` 分支直接 `raise ValueError("REQ-185 未接通：…")`。

## 0. 先读

1. `drawings/DRW-0057.md` 的 T06 段：`steps`（C-20…C-25 六个 case 的完整命令）、`deliverables`（D-22…D-26 + D-34）、`traces`（REQ-185 / AC-211）、`must_not`。
2. `prd/PRD-0001.md` 里 **AC-211 的 c1…c6 原文**（用 `py -X utf8 run/m11/show_m10a_contracts.py` 直接打印）和 **REQ-185** 原文。
3. `dispatch/M10/drw0057-rev3-author-prompt.md`：写这张图时对 T06 的意图与行锚点（`ledger_core.py:63/134/414`、`ledger_shapes.py:69`、`closure.py:150/1041`、`drawing.py:312/669/1144`）。
4. 现有实现：`ledger_core.EVENT_TYPES` 与 `allowed_roles()`、`ledger_shapes.SHAPES`、`review.waived` 的到期必填语义、`closure.py` 的报告/digest、`drawing.py` 的注册与关图门、`closure_debt._disposition` 的 `waived` 分支。
5. `tests/test_m10_debt.py`（T03 写的）：它是 AC-223 的消费者视角，会告诉你豁免证据在债务处置里长什么样。

## 1. 写集（越界即废）

- `src/codist/ledger_core.py`（1039 行，棘轮锚 1104，余量 65）
- `src/codist/ledger_shapes.py`（521 行，锚 580，余量 59）
- `src/codist/closure.py`（1360 行，锚 1476，余量 116）
- `src/codist/drawing.py`（1567 行，锚 1650，余量 83）
- `src/codist/closure_debt.py`（389 行，≤ 400，余量 11）
- 新建 `tests/test_m10_waiver.py`

**不许动**：`review.waived` 的既有形状与到期必填语义、`finding.adjudicated` 的 v1 解释、`review_debt.py`、真实账本、图纸、ARCH、`reviews/`、`docs/`、其它测试。

## 2. 要交付的行为（AC-211 c1–c6）

### 2.1 事件与形状（c6）

- `ledger_core.EVENT_TYPES` 登记 `evidence.waived`；`allowed_roles("evidence.waived")` **只允许 supervisor**。
- `ledger_shapes.SHAPES` 登记严格深形状，至少包含：绑定的 `finding`（code + artifact{kind,id,rev,hash} + finding_hash）、独立评审摘要 / 宿主复跑摘要、`review_id`、`decision_by`、授权 `seq`；**拒绝 `expires_at`**（豁免无到期）。
- 越权角色写 → 拒绝；缺字段 / 多余键 → 拒绝；`review.waived` 的到期必填**不变**。

### 2.2 两道授权不可合并（c1）

性质评审授权 ≠ 豁免授权。合法链路是"先性质评审、再操作员单独授权豁免"，两步都缺则拒；只给一步也拒。

### 2.3 不可豁免与绿门（c2/c3）

`affects_project` 不能豁免；`discipline_only` 也不豁免"当前绿门/PRD AC 红"这一条：宿主必须在**当前树**复跑绿门与 AC，红就是红。同时拒绝：永久负例失效、拒绝码错、断言被跳过/删改、P0/P1 未解、原证不可读或造假、无有权替代事件、继任任务未受理或未承接全部义务、账本/签名/权限完整性故障。

### 2.4 哈希绑定与漂移（c4）

豁免绑定制品哈希 + `finding_hash` + 评审/宿主复跑摘要；在锁内复核当前输入与授权，任一漂移则旧豁免失效（不是"仍然有效"）。

### 2.5 报告单列（c5）

`closure` 报告与 digest 把豁免**单列**，带原 finding、`review_id`、决定人、授权 seq，**不计入 verified**，与 R1 限期棘轮例外分开。

### 2.6 债务处置消费点（D-34）

`closure_debt._disposition` 的 `waived` 分支改为消费核验过的 `evidence.waived` + 操作员授权：合法则放行该笔债务；不合法（越哈希、越禁区、缺授权）一律拒。

## 3. 必须自证（命令 + 退出码贴进 report）

1. `{python} -m unittest tests.test_m10_waiver.Waiver.test_waiver_requires_nature_review`（c1）
2. `{python} -m unittest tests.test_m10_waiver.Waiver.test_affects_project_cannot_be_waived`（c2）
3. `{python} -m unittest tests.test_m10_waiver.Waiver.test_green_gate_still_required`（c3）
4. `{python} -m unittest tests.test_m10_waiver.Waiver.test_waiver_bound_to_finding_hash`（c4）
5. `{python} -m unittest tests.test_m10_waiver.Waiver.test_report_has_three_columns`（c5）
6. `{python} -m unittest tests.test_m10_waiver.Waiver.test_waiver_has_no_expiry`（c6）
7. 回归不许红：`{python} -m unittest tests.test_m10_debt tests.test_m10_repair tests.test_ledger_core_closure tests.test_event_payload_shapes`（前两项是 AC-223/AC-219 的证人；后两项是事件形状的既有契约）
8. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
9. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
10. 行数表（六个文件，逐一贴前后行数；写集里任一文件超锚即算失败）

**跑全量套件不是你的活**，督导会跑。

## 4. 硬约束

- 测试类名必须是 `Waiver`，六个方法名**逐字**照第 3 节（图纸 wiring 与 AC case 就指向它们）。
- 不许 `skip` / `expectedFailure` / 弱化断言；不许把"拒绝"用例写成"只要抛了异常就算过"——必须断言**具体拒绝码**与**没有副作用**（事件数、段/HEAD 字节）。
- 不许改 `review.waived` 到期语义、不许改 `finding.adjudicated` v1 解释。
- 不许伪造证据文件、不许读真实账本、不许写 Git、不许注册。
- **超出写集的改动先停下问**，不许先改再报。
- 证据纪律：每条结论指向可重跑命令与真实输出；评审起不来写 `review: unavailable (<错误摘要>)`，不许伪造结论。

## 5. 评审与回执

- 评审自己发起（`py -X utf8 scripts/review.py --prompt-file <review-task.md> --out <out.md> --model gpt-6.2-astra --effort high`）；通道故障只许标 unavailable。
- 回执 `dispatch/DRW-0057/T06/report.md`：按 c1–c6 逐条写"改在哪一行 → 为什么满足契约 → 哪条用例杀死变异的实现"，再贴命令与退出码、行数表、未做的事；卡住写清卡在哪条规则的哪个对象。
