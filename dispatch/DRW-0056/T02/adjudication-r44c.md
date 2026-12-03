# DRW-0056/T02 · R44c 阻塞裁定（S4 3b 契约冲突 + review_schema 写集外改动）

写于 2026-12-03T15:40-05:00。依据 `blocked-r44c.md`、`run/r44/31-doc.out`、
`tests/test_doc_review_run.py:5601-5623`、`src/codist/doc_receipt_binding.py:120-127`。

## 1. 事实

1. R44c 的五条 P1 与 P2-1 全部落地，针对性用例绿（`run/r44/21`–`27`）；C-2/C-3/C-4/C-5/C-6 绿。
2. C-1 只剩一处红：`test_delta_object_chain_gap_precedes_later_difference` 第 5608 行。
   断言要求“被拒报告仍逐条列出 `/coverage/tasks` 缺 T01”。实际返回只有一条
   `/input/doc_receipt/independence/reviewers`「执行证明列表缺失或与正文分片数不一致」。
3. 新原因**不是误报**：该场景的执行重放报告声明了正文分片却没有对应执行证明（输入在归档矛盾处已被拒），
   按 P1-1/P1-2 的口径这本身就是不成立的凭据，比“列出未覆盖项”更早、更硬。
4. `src/codist/review_schema.py` 被改（3 行）：带 `doc_receipt` 的报告序列化**不再排序 pins**，
   否则 P1-3 的“仅换序即拒”会被序列化器自己抹平。该文件**不在** rev5 的 `T02.declarations.writes` 里。

## 2. 裁定

**2.1 第 5608 行：准予按“移动检查面”调整，且必须更强，不许放宽。**

- 保留 5602–5607（stale / 零派发 / coverage 为空）。
- 把 5608 换成两条：
  1. 该响应的 findings **恰好一条**绑定拒绝，且 `path` 以 `/input/doc_receipt/independence/reviewers` 结尾
     （锁住“唯一绑定拒因”，避免以后又被别的分支顶掉）。
  2. **另加**一条 `require_execution=False` 的显式重建：同一批分片记录里 T01 必须作为未覆盖项出现，
     断言 `code == "E_FIELD_MISSING"` 且 `path == "/coverage/tasks"` 且 `"T01" in message`。
- 第 5623 行（3c，无矛盾字节、只缺归档原文）**一字不许改**：它仍是“未覆盖项逐条列出”的原判据。

理由：原断言要证明的语义是“未覆盖项不被静默吞掉”。在 3b 这样的**无凭据报告**上，正确结论是拒凭据，
逐项覆盖只能在真正计算过覆盖的路径上验；两条合起来比原来更强（多锁了唯一拒因，且没有放弃逐项断言）。

**2.2 `review_schema.py`：接受为 T02 范围内的必要改动，同时记债。**

- 允许保留这 3 行（不带 `doc_receipt` 的报告行为不变；带收据的报告保留题面 pins 顺序）。
- **记债**：rev5 的 `T02.declarations.writes` 漏登 `src/codist/review_schema.py`，属图纸声明遗漏（缺陷 A11）。
  收口前由督导在**一次性 amend** 里把该文件补进 `writes`（与后续写集变更合并，不单独开第 5 次 amend）。
- worker 不得自行 amend、不得手改图纸机器块。

## 3. 下一轮（R44d）边界

1. 只改 `tests/test_doc_review_run.py`（第 5608 行附近）与必要的**实现侧**修补；六条 P1 的实现不许回退。
2. 新增的两条断言必须**先红后绿**（红证据落 `run/r44/41-red-s4b.out`）。
3. 之后 C-1…C-6 全绿 → 自评审（`review-task-r44c.md`，带 `--timeout 1800`）→ 写 `report-r44.md`。
4. 若自评审再指新的 P0/P1：同轮修，最多两轮；不收敛就 `blocked-r44d.md`，不要动判据。
