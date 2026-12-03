# DRW-0058 / T03 复审（R2：回应 R1 的 4 P1 + 4 P2）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，不跑测试、不写文件）。复核 `dispatch/DRW-0058/T03/astra-r1.md` 的 4 P1 + 4 P2 是否真正关闭、有没有新绕过。

## 交付与写集

`src/codist/cross_dispatch_prior.py`（597/600）、`dispatch.py`（826/900）、`submit.py`（782/800）、`tests/test_m10_cross_dispatch.py`（845）。未改 `review*.py`/`supervisor*.py`/`closure*`/`arch`/`drawings`/`ledger`/`reviews`/`prd`。

## R2 声称的修复（逐项源码复核）

1. **P1-1 前报绑定**：派发准备期 `select_cross_dispatch_prior(..., persist=True)` 原子写 `dispatch-runs/<dispatch_id>.json`（锚定 `ledger_head_seq/hash`，已进账或已有报告不得补写）；受理只认运行证据并与工具重算的五字段摘要逐项比对；提交字段仅作断言。原“事后补摘要”用例改为拒绝，新增真绑定正例。
2. **P1-2 历史注入**：公开 `select_prior`/`verify_prior_continuity`/`select_cross_dispatch_prior`/`verify_cross_dispatch_prior` 删除 `events=`，强制自读已验证账本；快照复用收私有。
3. **P1-3 半截派发**：`eligible`（`requested`+`started`+`ended`）与 `all_task_seqs`（当前派发序号）分离，半截派发即使被传作 `dispatch_id` 也不能贡献前报。
4. **P1-4 适用契约**：仅对图纸声明 `REQ-202`、存在持久化绑定、或提交显式带前报断言字段的任务启用；旧任务/首轮按原语义受理；用真实 `supervisor_wake`/`supervisor` 提交形状覆盖。
5. **P2**：正式报告按 `codist/review@2` + `type="code"` + `candidate.json` 识别（不再看 `.review.json` 后缀）；受理边界 `recheck_cross_dispatch_prior` 复核竞态；`_CodedDispatchError` 透传 `.code`；`prior.path=null` 显式 `E_FIELD_OUT_OF_RANGE`，不再 `AssertionError`。

## 已跑证据（督导侧，无需重跑）

`test_m10_cross_dispatch` 14/14、`test_dispatch_events test_submit_review_report` 53/53、`test_code_bundle test_m10_gate_consistency` 10/10、`git diff --check` 0。

## 请重点追问（给行号、反例、最小修法）

1. **运行证据可伪造吗？** 普通提交方能否自行创建/改写 `dispatch-runs/<id>.json` 让受理通过？文件是否绑定到账本里真实 `started/ended` 的 dispatch_id、且写入后不可改（原子/只读/哈希）？“已进账或已有报告不得补写”在并发下是否成立？
2. **gating 能否被绕过？** REQ-202 任务的判定来自哪里（提交自报的图纸 pin？账本？）——提交方能否把自己伪装成“旧任务”从而跳过核验？反之，旧任务会不会被误判为 REQ-202？
3. **半截派发**：`eligible` 判定是否覆盖 `requested` 缺失、`ended` 失败、重复 `ended` 等畸形历史；被传作 `dispatch_id` 时是否在任何路径都不产生前报？
4. **竞态**：`recheck_cross_dispatch_prior` 与真正落账之间，报告被替换/新轮次出现/新派发写入，能否仍受理？复核结果是否带到落账边界，而不是只在核验时看一次？
5. **报告识别**：新识别规则会不会把 `reviews/RV-*.json` 之外的普通评审记录（非 code、占位、旧 schema）误当正式报告，或漏掉合法正式报告？
6. **旧任务**：真实 `supervisor_wake`/`supervisor` 形状下，M10A/首图任务无绑定字段时是否稳定 accepted，且不会因同任务已有报告而拒？
7. **范围**：有否改 code 三栏/`exits[]`/派发事件形状；`dispatch.py` 826 行、`submit.py` 782 行是否超出图纸声明的净增语义。

## 输出

首行或末行 `verdict: pass`/`fail`；按 P0/P1/P2/P3 列问题；给 R1 的 4 P1 + 4 P2 逐条对照表。
