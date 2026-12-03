# DRW-0056/T02 修复 R25：按 S4 保守判据替换窗口匹配

操作员已批准 `dispatch/M10/approval-s4.md` 的语义变更。先读 `dispatch/M10/investigation-0056-conservative-rule-result.md`（§2/§4/§5）与 `astra-r24.md`。

## 写集与预算

只改 `src/codist/review_checks.py`（≤1920，现 2157）、`src/codist/doc_review.py`（≤500，现 556）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。其它不动。

## 必须实现（S4）

1. **来源版归属一次**：从受信快照/执行/原始答卷/实际展示材料重放 `covered|clear`，把完整引文归入**唯一业务对象**；同对象内连续无截断的来源区间可接受；多候选不能全归同一对象、切口歧义影响归属、引文伸出对象、散文区未定义 → `prior_evidence_unverifiable`。禁止猜“最近对象”、禁止去相邻任务找同词。
2. **每跳按身份比原文**：保留项摘要与消费切片判定；另比较该项依赖的业务对象及实际被引对象的身份、成员关系、原始 UTF-8 区间。REQ 的关联 AC、跨项引用的 M2、上游材料都不能漏。用受信字节；重序列化/换行归一化/确认投影都不算原文。`traces.prd` 只有在与顶层 pin 一致、消费切片已验等价、证据未引用该 pin 成员时，才可从业务字节比较中排除。
3. **三态分流**：全链可证相同 → `inherited`；可独立证明当前版相对直接前驱有相关变化 → `delta_current` 并实际派题；中间跳已证变更 → `prior_chain_changed_intermediate`；缺原文/归属歧义/只有投影 → `delta_missing`；包与受信身份矛盾 → `stale`。**不能拿 rev1 与 rev3 的差异覆盖不可核的 rev2**。
4. **删除**跨版目标命中算法（`_str_units`、转义内偏移、逐 token KMP、重叠命中、`used_spans`、`_span_visible`、目标窗口重搜、重复 id 局部反证、仅继承用的 `_build_replay_window`）；`_slice_spans` 缩为按业务身份取原始区间与组合关系，归属不唯一时直接不可核。保留独立收据、真实分片重放、pins/切片、逐跳链、SHA、rubric、64KB 上限。

## 改判与保留（逐条写进报告）

- 改判重审/不可核：`prefixABC → prefix\u0041BC`、`😀 ↔ \ud83d\ude00`、`prior_chain` 数组重数变化、宽引文跨字段、`alpha"},` 跨对象逗号（不可核）。
- 保留继承：U+2028 外部位移、对象内连续宽引文、合法等价换钉（pins 等价 + 切片可证 + 证据未引用该 pin 成员）。

## 测试

- 新增 `test_delta_object_identity_and_raw_bytes`、`test_delta_object_chain_gap_precedes_later_difference`、`test_delta_object_equivalence_is_budget_independent`，均走 `run_document_review → document_receipt_inputs → run_document_review → verify_document_receipt` 真实入口，断言 `inherited/current/missing` 与 `ASSIGNED_KEYS`。
- 覆盖：相邻 T01/T02 的 `[]`、CR/CRLF、重复 id、外层逗号、缺中间原文、删计划换预算、篡改快照/执行 SHA。
- 保留原四项验收与 `test_delta_equivalent_repin_with_valid_task_traces`、`test_delta_confirmed_milestone_round_trip`、`test_delta_rebound_bundle_needs_trusted_execution`。
- `tests.test_doc_review_run` 16 项 + 159 回归、`git diff --check` 0。

不 commit、不改图纸/账本/ARCH/reviews、不自发评审。写 `report-r25.md`（`STATUS: done`）含改判表、行数、命令退出码；放不下写 `blocked-r25.md`。
