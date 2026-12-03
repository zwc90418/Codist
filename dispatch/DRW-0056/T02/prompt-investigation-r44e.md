# 独立调查：DRW-0056/T02 · 缺凭据报告为何在 `independence/reviewers` 被拒（R44c 之后）

你只做**只读调查**：可以读文件、跑只读命令（`git log/show`、`Select-String`、`python -c` 读文件），
**不得修改任何源文件/测试/图纸/账本**，唯一允许写的文件是本报告的落盘位置本身。

## 背景事实（都已实测，不要重新推翻）

1. `astra-r44.md`（评审，7888 B）给了 5 条 P1。R44c 修复轮把五条都落地了；靶向用例绿（`run/r44/21`–`27`）。
2. 现在 `tests/test_doc_review_run.py` 只剩 **1 个失败**，两种场景**同一处**：
   - 3b（`test_delta_object_chain_gap_precedes_later_difference`，归档 rev2 被写成 rev1 正文 → 矛盾字节）
   - 3c（同测试 3c 段，删掉 rev2 归档正文 → 只缺受信原文，无矛盾字节）
   两者现在都只返回一条：`E_REVIEW_RECORD_STALE` + `path=/input/doc_receipt/independence/reviewers`
   + `message=执行证明列表缺失或与正文分片数不一致`。
   修复前它们（至少 3b）会走到后面，返回 `E_FIELD_MISSING` + `path=/coverage/tasks` + 消息里带 `T01`。
3. 该 finding 来自 `src/codist/doc_receipt_binding.py:126-127`（`_answer_manifest`）：
   `if not shards or not isinstance(reviewers, list) or len(reviewers) != len(shards): return Rejected(...)`。
   调用点 `doc_receipt_binding.py:290`，在 `seal_prior_bytes` 内部；向上是
   `review_checks._load_binding:1335` → `verify_document_receipt:1464`。
4. 账本/图纸/ARCH 不许动；不允许 amend。

## 要回答的四问（逐条给 `file:line` 证据）

**Q1 — 到底是哪一份报告/收据在被签发？** 在 3c 的调用链里（`tests/test_doc_review_run.py` 的
`_run_and_verify_delta` → `review_checks.verify_document_receipt` → `_load_binding` → `seal_prior_bytes`），
被 seal 的是“本轮 rev3 报告自己的收据”还是“前驱 rev1 的收据”？请把 `report_input.doc_receipt`、
`rec`、`ex` 各自的来源与字段形貌列出来（尤其 `content_shards`、`exits`、`independence.reviewers`）。

**Q2 — 缺凭据在语义上是什么？** “声明了正文分片、但 `exits`/`reviewers` 为空”的报告，是
（a）降级路径的正常产物（评审在派发前就被拒，所以没有执行证明），还是
（b）一份自相矛盾、必须整份拒收的凭据？给出判断依据（生产端 `doc_review.run_document_review` 在
`ok=False` 时到底写了什么，逐字段）。

**Q3 — 最小修法。** 在**不削弱**这两条不变量（① 包内矛盾 + 缺 `.raw` ⇒ 零签发/零 `.raw` 读/零派发；
② 可变 `bytearray` 不得进入凭据）的前提下，让“未执行/降级”的报告仍然逐项报出未覆盖项。
请给：改哪一处（文件:行）、改成什么判据、为什么它不会打开“无证明也能验过”的口子。
如果结论是“测试断言本身该改”，也要说清改成什么、为什么那不是放宽。

**Q4 — 还有谁依赖当前严格性？** 全仓搜一遍（`tests/`、`src/`），列出会因为这条判据变松而失去覆盖的
地方；如果一处都没有，明说。

## 交付

报告写到 `dispatch/DRW-0056/T02/investigation-r44e.md`，结构固定：

```
## ROOT_CAUSE
## DECISION（Q2 的 a/b 判定 + 理由）
## PATCH PLAN（Q3：逐处 file:line + 改法 + 行数增减估计）
## ASSERTIONS（要保留 / 要新增 / 可删的实现耦合断言）
## RISKS（Q4 + 你判断的反例）
```

判据：**不要给“两种都可以”的答案**；必须选一条并说明为什么不选另一条。
