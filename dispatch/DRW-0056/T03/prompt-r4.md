# DRW-0056/T03 · r4：把「生效点 → 策略 → 宿主绑定」收成一个解析器

R2 复审（`dispatch/DRW-0056/T03/carbon-r2.md`）判 **fail，P1=3**，三条全在
`review_checks._check_doc_receipt_gate` / 前版解析这一小块，而且是**同一个根因的三个面**：

> 策略（要不要收据 / 要不要原生 / 要不要 exec）应该由**被注册对象的时点**决定；
> 宿主绑定（author / exec 摘要）应该**只在策略对该对象生效时**从账本取。
> 现在这两件事混在一个 `at` 变量上，于是出现「未来生效事件清掉调用方显式摘要」（fail-open）
> 和「历史收据被套用新策略」（误拒）。

**这是第 2 次修这个位置。若本轮仍不收敛，我不再补第三轮补丁，改派独立调查 worker 找根因**（项目收敛规则）。
所以请按下面的统一模型改，不要再局部打补丁。

## 三条 P1（复现路径都来自 R2）

1. **显式 `prior_report` 绕过前版策略**（`review_checks.py:1750`、`:1592`）。给 `document_receipt_inputs`
   同时传同一 `prior_report` + 匹配宿主摘要 + 作者 + 同一 `prior_loader` → loader 调用 0 次、原文被读、
   `receipt_verified=True`，rev2 继承了前版的 `REQ-01/AC-01/AC-02`。
   自动查找路径会在 `/input/doc_receipt/exits/0` 拒，**显式路径必须走同一解析器**。
2. **合法历史收据被提前套用原生策略**（`:1003`、`:1022`）。PRD rev1（12:00）收据可读、摘要一致、成功行缺
   旧格式允许省略的 `receipt_hash`；13:00 才有生效事件。现在 `require_native=bool(ledger_exec)` → 误拒。
   应以**对象时点**算出的 `required` 决定 `require_native`。
3. **未来生效事件清掉调用方显式摘要（fail-open，最严重）**（`:1004`、`:1010`）。对完整原生收据传**错误**的
   `trusted_exec_sha256` → `/input/doc_receipt/exec` stale；仅加入一条**13:00 的未来生效事件**（对象时点 12:00 不变）
   → 变成 `pass`、findings 为空。因为 `at` 一旦为真就把绑定换成账本值（此处为 None），`need_exec` 变 False。

## 要落成的统一模型（照这个改）

1. **一个解析函数**（建议 `review_inputs` 里，`review_checks` 只调用它），输入 `(events, artifact, object_at, caller_trusted_exec, caller_author)`，输出：
   - `applies: bool` —— 账本里存在**有效且已生效**（生效点 ≤ `object_at`）的 `doc_review_effective@1`；
   - `policy` —— 按 `object_at` 与 `applies` 解析出的 `required`（要不要收据）/`require_native` / `need_exec`；
   - `trusted_exec`、`author` —— `applies` 为真时取账本 `doc_review_host@1` 绑定；**`applies` 为假时保留调用方显式值**，
     且调用方给了就必须核对，不得因为“没有生效事件”而丢弃。
2. `require_native` 一律等于按对象时点算出的 `required`（不是 `bool(ledger_exec)`）。
3. 前版解析（`_verify_prior_node` / `prior_document_loader` / 显式 `prior_report`）**共用同一解析器**，
   按**前版对象时点 + 前版注册时点**取策略；显式与自动两条路径的行为必须一致（用同一份输入两条路径结果相同）。
4. 判据不变量的表述（写进 docstring 一句话）：**生效与否只看对象时点；绑定来源只看生效与否。**

## 反例（每条都要有新用例，并且要有“临时放宽则变红”的变异）

| # | 反例 | 期望 |
|---|---|---|
| E1 | 显式 `prior_report` = 缺 `receipt_hash` 的成功行 / `custom-cli`+`declared` 的证明，其余材料齐 | 拒（与自动查找同码同路径），loader 调用次数与自动路径一致 |
| E2 | 12:00 对象的合法历史收据（缺 `receipt_hash`）+ 13:00 生效事件 | **pass**（不得误拒） |
| E3 | 完整原生收据 + **错误**的 `trusted_exec_sha256` + 13:00 的**未来**生效事件（对象时点 12:00） | 仍 stale 在 `/input/doc_receipt/exec`（**不得因未来事件而放行**） |
| E4 | 生效后（对象时点 14:00）同类收据 | 仍 pass（反误杀，回归） |

`run/t03-r4/mutations.py`：至少对 E1/E2/E3 各造一条变异（改生产代码），证明对应用例会红。

## 预算与禁令

| 文件 | 现在 | 上限 |
|---|---|---|
| `src/codist/review_checks.py` | 1807 | **1817** |
| `src/codist/review.py` | 2089 | 2105 |
| `src/codist/review_inputs.py` | 312 | 400 |
| `src/codist/review_record_gate.py` | 279 | 400 |

不许压成一行多语句、不许删注释凑额度；不碰 `ledger/**`、`**/REGISTRY.json`、`drawings/**`、`arch/ARCH-*`、`prd/**`、
`reviews/**`、`OWNERS.json`、`.codist/agents.json`；不 commit/stash/checkout；真实账本零写入。

## 验收（证据落 `run/t03-r4/`）

C-1 `-m unittest tests.test_doc_review_run`（≥74）· C-2 `test_m6_review + test_m8_review_formal_guard`（≥69）·
C-3 五套回归（≥93）· C-4 E1–E4 四条新用例 + 变异 3/3 expected_red · C-5 `arch check` 0 · C-6 `drawing check --stage full` pass ·
C-7 `git diff --check` 0 · C-8 行数表。

报告 `dispatch/DRW-0056/T03/report-r4.md`（首行 `STATUS: done`）：统一解析器的形状（签名 + 调用点）、
四条反例怎么造、变异证据、行数表、C-1…C-8、未做项。
