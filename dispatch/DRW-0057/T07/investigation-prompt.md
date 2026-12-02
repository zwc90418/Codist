你是本仓的独立调查 worker（只读）。任务是给督导一份**可直接执行的设计裁定**，用于把 AC-214（同哈希门禁裁决）从"图纸写集不足、四条硬冲突"的僵局里解出来。

## 已发生的事实（不要重复论证，直接用）

- `DRW-0057` rev9 的 `T07`（kind=build，AC-214，5 条用例 C-26…C-30）已派工一次，worker 按 `must_not` 停止线**零改动**报 `propose(repair)`：`dispatch/DRW-0057/T07/blocked.md`（四类阻塞 A/B/C/D，含精确 file:line 与实测行数）。
- 督导已确认其**阻塞 A 属实**：`drawings/DRW-0057.md:3947-3952` 本来就写着"当前缺的门禁裁决接线：M10A 内、T07 派工前由督导确认精确增量写权"，而督导没做这步就派了工——这是图纸/派工缺陷，不是 worker 的错。
- 现行消费点：`src/codist/closure_debt.py:278-306`（`_disposition` 的 `adjudicated` 分支 + `_gate_binding`）。**注册（`drawing.py`）、关图（`drawing.py`）、收口（`closure.py`/`closure_model.py`）、升级简报（`supervisor_brief.py`）零处消费 `finding.adjudicated@2`。**
- 行数现状（`codist.arch headroom` 实测）：`ledger_shapes` 597（配额 620，余 23）、`closure` 1497（配额 1500，余 3）、`drawing` 1676（配额 1680，余 4）、`closure_model` 930（余 0）、`closure_debt` 430（无配额，余 0）、`review_debt` 1985（余 0）、`supervisor_brief` 400（余 0）。
- 可用授权：账本 seq 1466 的 `grant.recorded`（`operator@2026-11-30T08:18+08:00:m10a-ratchet-growth-50pct`，`ratchet_headroom@1`，M10A，到期 2026-12-31，"单文件 ≤ +50%，督导逐例裁量"）；已用 4 笔 `ratchet.allocated`（`ledger_shapes→620`、`closure→1500`、`drawing→1680`、`closure_model→930`）。`ratchet.allocated` 的上限是 `max(from, limit) + limit/2`。
- 两处**存量红**（与 T07 无关但必须有人处置）：`tests.test_review_debt.RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing` 实测 `81 != 76`（`reviews/REVIEW-DEBT.json` 81 行 vs `tests/support.py:64 EXPECTED_DEBT_TOTAL`）；`tests.test_plan_segments` 的 allowlist 用例（43 处 `current.jsonl` 引用未登记，分布 11 个文件）。

## 你要交的东西（写进 `dispatch/DRW-0057/T07/investigation.md`，中文，结论先行）

1. **`finding.adjudicated@2` 的最终口径**：以 `prd/PRD-0001.md` 的 REQ-188 / AC-214 原文为准（引行号），逐字定出必填键、可选键、`source`/`ruling`/`code`/`artifact{kind,id,rev,hash}` 的语义；说明"原 finding 原文"如何保留（哪个键）；说明与 `closure_debt.py:298-303`、`ledger_core.py:427`（拒绝码）、`tests/test_event_payload_shapes.py:390`、`tests/test_m10_debt.py:381-390` 各自的冲突与**唯一解**（谁该改、改成什么）。
2. **操作员授权怎么绑定**：复用 `capability_ref` 字符串，还是给 `grant.recorded` 增 `scope.kind=gate_adjudication@1`？给出理由与最小代价方案（注意 `ledger_shapes.GRANT_SCOPE_FIELDS`）。
3. **最小真实消费接线**：注册、关图、收口、升级简报四处各自的**落点函数与增量行数**；能否用一个新的 domain 模块（≤400 行，ARCH 需预登记 planned）承载 @2 判定，让四处只剩薄调用（R3/R4/R16）；给出每文件的目标行数与所需 `ratchet.allocated` 额度（`to` 值必须 ≤ `max(from,400)+200`，且要写清 from 用哪一次的实测）。
4. **amend 方案**：需要新增哪些任务（task_id、kind、title、写集、depends_on、要覆盖哪几条 C-26…C-30）、是否把 T07 的交付整体并入新任务（注意：**不要用 `task.skipped{kind:superseded}`**——这张图的每个后继都依赖前驱，superseded 会触发 `E_DEPEND_SKIPPED` 自环；前驱保持未终态即可）；新增模块要不要先升 ARCH（planner/`arch register` 的 planned→existing 流程）。
5. **两处存量红**：谁处置、并入哪个任务（同一变更理由才可并）、写集是什么；给出"这不该由督导手改代码"的最小任务定义。
6. **施工顺序与验收映射**：新任务落地后 C-26…C-30 分别由哪条命令证明，注册/关图/收口三处"真实消费路径"各由哪条正例证明（必须是真实入口，不是夹具代证）。
7. **风险清单**：最可能让这轮再次失败的三件事，以及每件的早期信号。

## 约束

- **只读**：不改任何文件、不跑会写盘的命令、不跑测试套件（`unittest` 会写临时文件，也不要跑）；可以用 `read` 类命令、`grep`、`git log --oneline`。
- 不许改 PRD/AC/四禁区（PRD 超范围共签、删改 ADR/层级/层边/技术选型、收窄范围/豁免 P2/改 REQ-39 上限、二次 argue）。
- 结论必须可执行：每条裁定给出"哪个文件、哪一行、改成什么、多少行"，不要写"建议考虑"。
- 你的报告只有督导会读；请把"我认为应该先做 X 再做 Y"写成明确的执行顺序。
