# DRW-0057 / T11 施工合同：AC-211 路线 B（收据与输入身份收敛到一个 domain 模块）

**这份合同直接来自调查稿 `dispatch/DRW-0057/T10/investigation.md`**（`codex gpt-6.2-astra` 高思考强度，判定「AC-211 能在现有分层里按字面闭环，但现树不能受理」）。调查的核心结论只有一句：

> 前置不是再建一套账本，而是让**签发、注册、关图、销债、收口**都能回答同一个问题：**宿主实际跑绿的那组输入，是否就是现在准备提交的那组输入**；并且把「能解释历史摘要」与「本次证据没有变化」分成两个判据。

不要重新发明一套方案，就按调查稿的路线 B 最小版执行。

## 0. 先读（按顺序，别跳）

1. `dispatch/DRW-0057/T10/investigation.md` 全文——尤其 §二（最小基础设施）、§三（路线裁决）、§四（派工单）。
2. 两份评审：`dispatch/DRW-0057/T09/astra-r1.md`、`dispatch/DRW-0057/T10/astra-r1.md`。
3. `drawings/DRW-0057.md`（rev7）的 T11 段：C-40…C-42、D-61…D-68、写集、`must_not`。
4. 现有实现：`src/codist/evidence_waiver.py`（397 行）、`src/codist/ledger_store.py:62` 的 `_approve_waiver`、`src/codist/closure.py` 的 `run_waiver_rerun`/`_collect`/`confirm`、`src/codist/drawing.py` 的 `_waiver_run`/`record_evidence_waiver`、`src/codist/closure_debt.py` 的 `waive_decision`、`tests/test_m10_waiver.py`。

## 1. 写集与行数上限（超限即违例）

| 文件 | 当前 | 上限 |
|---|---:|---:|
| `src/codist/waiver_receipt_model.py` | 新建 | ≤ 180 |
| `src/codist/evidence_waiver.py` | 397 | ≤ 327（净减 ≥ 70） |
| `src/codist/closure.py` | 1499 | ≤ 1554 |
| `src/codist/drawing.py` | 1675 | ≤ 1710 |
| `src/codist/ledger_store.py` | 415 | ≤ 415（净增 0） |
| `src/codist/closure_debt.py` | 428 | ≤ 430 |
| `src/codist/closure_model.py` | 923 | ≤ 935 |
| `tests/test_m10_waiver.py` | 1163 | ≤ 1323 |

**不许动**：真实账本、图纸、ARCH、`reviews/`、`docs/`、其它测试、`review.waived` 到期语义、`finding.adjudicated` v1 解释。

## 2. 要做的事（按调查稿，逐条）

### 2.1 新模块 `waiver_receipt_model.py`（D-61）

纯 domain、无 I/O、无时钟、无进程：输入清单（含 setup/case **执行顺序**、负例期望码、文件断言、原 finding、评审原件、正值本、继任依据）、收据规格与构建、继任义务比较、按**声明输入**取内容身份（不按后缀猜）。**不许**提供"任意字典即可信宿主"的接口。

### 2.2 原模块瘦身（D-62）

`rerun_spec` / `_supersession_checks` / `build_rerun_receipt` 迁出；`decide` 与八项硬检查留在原处；净减 ≥ 70 行。

### 2.3 提交守卫（D-63，`closure.py`）

**先固定输入 → 再从该输入读取与执行 → 最后在锁内比当前输入、已验证账本头和实际核验时刻的授权**。版本不一致就重收集或拒；长命令不占账本锁。幂等与追加共用同一守卫。历史解释调用冻结算法，**不得**冒充本次幂等；当前提交只比当前决定摘要。

### 2.4 注册与关图（D-64，`drawing.py`）

注册用候选正本、消费核当前正本；PRD/finding 缺失一律拒（不得按空集通过、不得退回调用方 `block`）；AC 为 `cases` 型时必须跑作用域内的 case 与 setup（按声明顺序，setup 失败不跑 case）。

### 2.5 写边界（D-65，`ledger_store.py`）

缺宿主收据或收据与新输入不一致即拒；裸追加**不得**重放旧收据；store 不反向导入 service。

### 2.6 销债时间（D-66，`closure_debt.py`）

区分"算到期债的日期"与"验授权有效期的带时区瞬间"；缺正本即拒，不退回凭证自述。

### 2.7 报告与摘要（D-67，`closure_model.py`）

三栏决定集同源投影；仅改有效 R1 例外的 owner/due 也必须改变当前摘要；历史事件按旧口径可解释但不等于幂等。

### 2.8 五组证据（D-68，`tests/test_m10_waiver.py`）

调查稿 §四列的五张收据，逐张落地（六个 PRD 方法名保持不变）：

1. 签发与完整性：合法链恰增一笔无到期豁免；裸追加/空落账人/错对象/`expires_at` 零业务追加；四个越权角色各留一笔拒绝审计。
2. 同一组门：任务命令绿但作用域内 case 红 → 签发与关图均拒；setup 按序只跑一次、失败后 case 未执行。
3. 真漂移：只删改断言源码（不改参数与退出码）→ 旧授权不得签发/注册；收集后锁前改被门读取的 JSON 夹具或撤权 → 不得关图、不得报幂等成功。
4. 继任/正本/时间：`A/T02` 已受理、`B/T02` 未受理必须拒；真实 `B/T02` 已受理且承接全部义务才通过；删正本不得销债；中午到期的授权上午可用、到期瞬间起不可用，下午事件不得影响上午判定。
5. 报告与历史：只改有效 R1 的 owner/due → 报告明细与当前摘要必变；仍全绿则恰追加一条收口，再提交零追加；旧两键 golden 事件仍可读、字节不变。

**已知的错**（必须修，不许用放宽写门来"修"）：`tests/test_m10_waiver.py` 的 `test_waiver_has_no_expiry` 现在用裸 `append` 造合法事件，而写边界已强制要求宿主收据 → 把该正例改成走**宿主签发入口**。

## 3. 必须自证（命令 + 退出码 + 收据内容贴进 report）

1. `{python} -m unittest tests.test_m10_waiver -v` → 0（C-40，AC-211 c1–c6）
2. `{python} -m unittest tests.test_m10_waiver.Waiver` → 0（C-41，五组证据）
3. `{python} -m unittest tests.test_event_payload_shapes tests.test_ledger_core_closure tests.test_arch_schema_versions tests.test_m10_debt tests.test_m10_repair tests.test_m10_rituals` → 0（C-42）
4. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
5. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
6. `py -X utf8 -m codist.arch headroom` → 上表八行都不得负剩余，贴出来

**每张收据要写**：fixture 改了什么、命中哪道关、业务事件前后计数——不只贴退出码。

## 4. 停止线（只有这些情况允许停下 `propose(repair)`）

- 需要改 PRD 范围、AC 判据、ADR/层级方向、已发事件的两键契约；
- 需要把未解的 P2 或"暂不支持某合法场景"当结案（调查已判定这属于缩范围）；
- 需要对同一失败结论发起第二次 argue。

以上一律只交 `propose(repair)` + 具体反例 + 你卡住的行号，由督导上呈操作员。**其余情况不许停**：预算不够就按调查稿的"迁移不复制"把行数腾出来。

## 5. 评审与回执

- 复审用 `py -X utf8 scripts/review.py --prompt-file <review-task.md> --out <out.md> --model gpt-6.2-astra --effort high`；**连续两轮评审 fail 的项要逐条引用行号回应**，复审到 `verdict: pass` 才写 `STATUS: ready`。
- 回执 `dispatch/DRW-0057/T11/report.md`：按 §2.1–2.8 逐条"改在哪一行 → 为什么满足契约 → 哪条证据杀死变异"，再贴命令、收据、行数表、未做的事。
