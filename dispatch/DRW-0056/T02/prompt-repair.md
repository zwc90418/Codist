# 修复：DRW-0056 / T02（按独立调查的 AC-234/c3 判据重做 delta 继承）

你是修复 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0056 rev1 / T02**（不升版）。上一轮 4 次评审 fail 后 worker 退出，督导已派独立调查，裁定见 **`dispatch/M10/investigation-doc-delta.md`**（先读全文，按「T02 立刻可执行的修改清单」1–5 逐条做）。

## 一句话

**维持 rev1 图纸**（不改任何 REQ/AC、不扩写集），把 delta 继承判据按调查重做：三类分流（新增/真变化 → 本轮审；未变且证据齐 → 继承并留出处；应继承但证据不足 → 缺口）、两层快照、逐边转移校验、历史事实可重放；并修调查点名的两处误判（注册投影当正文哈希、无前报时未改项被送去本轮作答）。

## 必做

1. **三类分流**：宿主先生成本次 scope 的三类判定；`prior_report=None` 或无可用前报时，**未改项记 `missing` + 原因、不进顶层 coverage**，不得送模型作答后记 `current`。
2. **两层快照**：候选原文字节（`kind/id/rev/path/sha256/bytes_len`）与解析后机器内容分开；注册投影不能当正文哈希（走已注册正文读取路径）。旧原文按内容哈希保留在 T02 证据包内。
3. **收据链**：报告→收据→执行事实→分片→原答卷可逐行重放；继承出处含来源版、制品 SHA、报告 SHA、收据 SHA、分片 SHA 与项摘要。
4. **逐边转移**：A→B→A 场景里 rev3 相对 rev2 的真实变化不得跳到 rev1 继承；每一条继承边都要两端项摘要与上游切片核验；来源版严格递减。
5. **里程碑**：用正式 `MILESTONES` 草案 + 确认事件的 `plan_digest`（不是 `PLAN`/`subject`），并补**真实 confirm 端到端**的正例（不是手写事件）。
6. **等价换钉**：先验两处 pin 一致，再把重复 pin 身份从业务行摘要分离；`drawing_registry` 生产投影造夹具，不用手写 JSON。
7. **测试**：八个方法名全留；按调查 §6 保留业务断言，删实现耦合断言（`inspect.signature` 参数名、AST helper 自测、固定提示词、`>4` 片/`>2` 证据片常数）；补调查点名的 7 条新测试（`test_delta_missing_prior_keeps_unchanged_rows_missing`、`test_delta_reverted_item_cannot_skip_registered_predecessor`、`test_delta_confirmed_milestone_round_trip`、`test_delta_drawing_projection_is_not_source`、`test_delta_equivalent_repin_with_valid_task_traces`、`test_delta_middle_hop_changed_slice_only`、`test_delta_prior_replay_requires_historical_facts`）。

## 约束

- 写集：`src/codist/doc_review.py`、`src/codist/review_model.py`、`src/codist/milestones.py`、`src/codist/review_checks.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- 行数：`doc_review.py ≤400`、`review_model ≤616`、`milestones ≤948`、`review_checks ≤1817`；超了停手报数。
- 不写 `prd/**`/`arch/**`/`drawings/**`/`reviews/**`/`ledger/**`/`dispatch/**` 其它目录；不改 `review.py`/`review_transport.py`；不新增事件类型。

## 自证

```
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_delta_coverage_needs_prior_evidence
py -X utf8 -m unittest tests.test_doc_review_run.DocReviewRun.test_sharded_receipts_rebuild_coverage_within_size
py -X utf8 -m unittest tests.test_doc_review_run
py -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path
py -X utf8 -m unittest tests.test_milestones tests.test_review_model
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
(Get-Content src/codist/doc_review.py).Count; (Get-Content src/codist/review_checks.py).Count
git diff --check
```

## 评审与回执

- 自评审：`py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0056/T02/review-task-r6.md --out dispatch/DRW-0056/T02/astra-r6.md --model gpt-6.2-astra --effort high --timeout 2400`
- `pass` 前只写 `blocked.md`；pass 后 `report.md`（首行 `STATUS: done`）：①三类分流规则 ②两层快照与收据链 ③逐边结果 ④测试退出码 ⑤行数 ⑥剩余风险。
