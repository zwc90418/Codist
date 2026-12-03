# DRW-0056/T02 收尾修复：关闭 R17 的 1 条 P1

只改写集：`src/codist/review_checks.py`、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。其它文件一律不动（`doc_review.py` 只允许在你证明必须时改，且仍 ≤400 行）。不要碰 `review*.py` 其它文件、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`prd/**`。

## 现状

R9–R16 的修复已在树上，测试全绿。R16 复审只留 1 条 P1，见 `dispatch/DRW-0056/T02/astra-r17.md`（请先读它）。上一轮 worker 在启动 R17 复审后通道 404 断线，本条 P1 未修。**本轮不要自己发起评审**：修完、跑完测试、写报告即停；评审由督导另起。

## 本轮唯一 P1（必须关闭）

**多行引文越过空白行后丢失字段标签，退回行上下文比较，导致跨字段误继承。**

- 反例：rev1 把 `"title":` 与值 `"\u0041",` 分行并夹两个空白行，另有 `"from_state":"A"`；rev2 只互换两个字段名。两版解码值、项摘要、引文邻行相同。证据行范围向上扩一行包含空白行后，`verify_evidence` 仍接受引文，但 `review_checks._in_spans`（L1606–L1613）因空白行不与任何词元区间相交而提前 `return False`，`_tags` 从未收集；于是 `_norm_evidence` 得 `span_tags=None`、`in_slice=False`，`_evidence_preserved`（L1644）退回 `ctx` 比较并返回 `ok`，`REQ-01` 错入 `inherited`，应入 `delta_current`。
- 最小修法（评审给出）：先按 `quote` 在 `rj[ls:le]` 的实际命中位置收集来源字段标签，**独立于**整段 `in_slice` 判定；`_evidence_preserved` 每跳只要来源有 `span_tags`，就必须在所有带同标签的词元里找到逐字 `quote`（`after` 按元素索引标签），不得退回行上下文；`in_slice` 的既有整段判定保持不变，供其它路径使用。
- 注意：该反例中 `_norm_evidence` 的 `cands` 可能为空、`slice_pair` 为 None；标签比对必须能跨 `spans` 的所有键按键内标签查找，不能只看 `spans.get(sp_key)`，否则会把合法保留误判成 `cur_changed`。
- 回归：新增上述「分行 + 空白行 + 互换字段」端到端用例，断言 `REQ-01` 在 `delta_current`、不在 `inherited`；同时保留 R16 的单行互换用例与 `prefixABC → prefix\u0041BC` 正例，并补一条「合法多行引文（含空白行）在正文未变时仍可继承」的正例，防止把拒绝做成误杀。

## 约束

- 行数上限（不得超）：`review_checks.py ≤1817`、`doc_review.py ≤400`、`review_model.py ≤616`、`milestones.py ≤948`。当前 `review_checks.py` 正好 1817，**净增为 0 才能收盘**；用压缩/重构腾行，不许删断言、不许放宽判据、不许把失败降级为警告。
- 这是同一类「引文跨字段替代」的第 5 次补丁。若你判断再叠启发式无法根治、必须改证据归属的结构（例如评审时由模型显式给字段键），**先按上面的最小修法修到可验证**，再在 `report-r17.md` 里单列「结构性风险 + 最小重构方案」，不要擅自改协议。
- 测试：`python -X utf8 -m unittest tests.test_doc_review_run`（16 项）与 `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 项）全绿；`git diff --check` 0。
- 不 commit、不改图纸/账本/PRD/ARCH/reviews、不新增事件类型。

## 收据

写 `dispatch/DRW-0056/T02/report-r17.md`：`STATUS: done`，逐条列出改动文件/行号、两条测试命令的退出码与计数、`git diff --check`、四个文件行数、新回归用例名与断言。若行限放不下，写 `blocked-r17.md`：给出所需净行数、卡点、最小拆分方案，**不许超行**。
