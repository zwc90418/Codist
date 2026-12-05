# 调查任务：AC-211（`evidence.waived`）两轮返工仍未收敛，请判定"要做到什么程度才算对"

你不是施工者，**不许改任何代码、不许跑测试套件**。你只做一件事：读代码、读契约、读两份独立评审，给出一份**可执行的收敛判据**，让督导和下一个施工班不必再猜。

## 事实（都已实测，不用复验）

- AC-211（PRD-0001 rev52）要求 `evidence.waived` 这条豁免证据链：c1 两道授权不可合并；c2 `affects_project` 与"永久负例失效/断言被删改/P0P1 未解/原证不可读或造假/无有权替代事件/继任未受理"等硬清单不可豁免；c3 绿门在**当前树**重跑，红即不得关；c4 绑定制品哈希与 `finding_hash`，锁内复核、漂移即失效；c5 closure 报告/digest 三栏（verified / 豁免 / R1 限期例外）且豁免不计 verified；c6 事件与形状登记，拒 `expires_at`，`review.waived` 到期语义不变。
- 两轮实现（T09、T10）与两份独立评审（`dispatch/DRW-0057/T09/astra-r1.md`、`dispatch/DRW-0057/T10/astra-r1.md`）都判 fail。第二轮评审承认大部分绑定缺陷已闭环，但仍指出：c3 的验收把 `cases` 型 AC 排除在复跑清单外、快照不含测试源码/夹具；c4 的继任任务跨图匹配仍有洞；c5 的 `prior_digest` 回放不分版本；`closure_debt` 在图纸正本缺失时退回凭证自述；写边界对直接 `append` 关闭了复跑复核；落账者缺 `id` 时跳过同主体检查。
- 当前 `tests.test_m10_waiver` **有 1 个 error**：`test_waiver_has_no_expiry` 的旧夹具没有"宿主当前树复跑收据"，而写边界现在强制要求（`ledger_store._approve_waiver` → `evidence_waiver`）。
- 预算：`evidence_waiver.py` 397/400、`closure_debt.py` 428/430、`ledger_core.py` 1102（相对基线 1104）、`closure.py` 1499/1560、`drawing.py` 1675/1720、`ledger_shapes.py` 597/660、`ledger_store.py` 415/545。**新模块已接近上限**，继续堆逻辑只能靠拆模块或删减。
- 本仓是施工链工具（ledger/drawing/closure 都吃自己写的账本），AC-211 是 M10A 收口的前置之一；M10A 还有 AC-214、AC-223、AC-224 与发布卫生在排队。

## 你要回答的四个问题

1. **逐条判定**：两份评审里的 P1/P2 共十余项，哪些是 AC-211 文本**明确要求**的（引出 PRD 行号），哪些是评审者**自行加码**（技术上更稳，但不是本 AC 的判据），哪些与既有契约冲突。给一张三列表：`评审项 | 判定（必做/可降/超出） | 依据（PRD 或代码行号）`。
2. **能不能在当前架构里做到**：AC-211 的 c3/c4/c5 是否隐含"需要一个快照/收据基础设施"（例如把测试源码、夹具、门禁脚本纳入复跑摘要；给 digest 加版本号）？如果隐含，给出**最小**基础设施清单（模块、事件、字段），并指出它与现有 `closure_model.evidence_digest`、`plan`、`REVIEW-DEBT` 的关系。
3. **三条路线**：A = 在现有预算内做"最小诚实实现"（说明哪些判据必须降级并被谁在何处记录为债务）；B = 新增一个 domain 模块/事件承载快照与版本化 digest（给预算与对 ARCH 的影响）；C = 需要操作员授权（缩 AC 范围或放宽 c4/c5 的判定）。每条写清：能闭环哪些评审项、还剩哪些、代价、风险、是否触碰四禁区（PRD 范围、ADR/层级、缩范围/豁免 P2、二次 argue）。
4. **下一步的具体动作**：如果你推荐某条路线，给出**按文件、按函数、按行数**的改动清单，以及"如何证明它真的生效"的 3–5 条可重跑判据（不是"跑一遍测试"这种泛泛之谈）。

## 允许你读的东西

- `prd/PRD-0001.md` 的 AC-211 c1–c6 与 REQ-185、REQ-188、AC-214、AC-223 原文（`py -X utf8 run/m11/show_m10a_contracts.py` 可打印 AC-211/AC-214）。
- `dispatch/DRW-0057/T09/astra-r1.md`、`dispatch/DRW-0057/T10/astra-r1.md`、`dispatch/DRW-0057/T09/report.md`、`dispatch/DRW-0057/T09/prompt.md`、`dispatch/DRW-0057/T10/prompt.md`。
- 代码：`src/codist/evidence_waiver.py`、`src/codist/ledger_store.py`（`_approve_waiver`）、`src/codist/ledger_core.py`、`src/codist/ledger_shapes.py`、`src/codist/closure.py`（报告/digest/confirm）、`src/codist/closure_model.py`、`src/codist/drawing.py`、`src/codist/closure_debt.py`、`tests/test_m10_waiver.py`。
- `arch/ARCH-0001.md` 的模块与层，`docs/M10-BACKLOG.md`、`dispatch/M10/status.md` 的末尾几节。

## 输出

写到 `dispatch/DRW-0057/T10/investigation.md`（≤ 250 行，中文，结论先行）：

- 一句话结论：**AC-211 在当前架构里能不能"按字面"闭环**（能/不能/需要什么前置）。
- 上面四问的答案（表格优先，行号必须具体）。
- 一张"下个施工班直接照着做"的清单：先做什么、做到什么程度算过、什么情况下必须停下来问操作员。
- 明确写出：**哪些判定我会被要求上呈操作员**（因为触碰四禁区或需要缩 AC）。
