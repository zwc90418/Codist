# DRW-0056 / T02 自评审复审（R17：回应 R16 全部 1 条 P1 + 1 条 P3）

你是只读代码评审者（`gpt-6.2-astra`，`high`，只读沙箱，**不要运行测试套件或任何写入命令**）。
请逐条复核 DRW-0056 rev1 / T02 对 R16（`dispatch/DRW-0056/T02/astra-r16.md`）全部 **1 条 P1 + 1 条 P3** 的修复是否彻底、无新回归或绕路。

## 本任务写集与边界（请仅评写集，工作区中 0058/0059 改动不在范围）

- 写集：`src/codist/doc_review.py`（398/400）、`src/codist/review_model.py`（616/616）、`src/codist/milestones.py`（934/948，零改动）、`src/codist/review_checks.py`（1817/1817）、`tests/test_doc_review_run.py`、`dispatch/DRW-0056/T02/**`。
- **零改动约束**：`src/codist/review.py`、`src/codist/review_transport.py`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`ledger/**` 均未改；不新增事件类型。

## R16 全部 2 项修复对照（请逐项源码复核）

- **R16 P1（里程碑词元区间保留字段身份与 `after` 元素索引，来源版锁定字段标签，后续每跳仅在同一字段/索引内匹配引文）**：
  - `review_checks._slice_spans`（L1575–L1580）：为里程碑词元区间附加字段标签三元组 `(vs, ve, tag)`：`id`→`("id",)`、`title`/`scope`→`("scope",)`、`from_state`→`("from_state",)`、`to_state`→`("to_state",)`、`after[i]`→`("after", i)`、确认计划 `requirement_milestone[rq]`→`("rm", rq)`。
  - `review_checks._in_spans`（L1606–L1613）与 `_norm_evidence`（L1627–L1631）：`_in_spans` 支持可选 `_tags` 收集命中词元的字段标签，`_norm_evidence` 同步把跨上游最小区间长度计算改为 `sp[1] - sp[0]` 并在结果中保存 `span_tags`（排序元组）。
  - `review_checks._evidence_preserved`（L1634、L1644）：当 `ev_rec["span_tags"]` 非空时，后续每跳要求每个来源字段标签 `tg` 均存在同标签词元 `sp[2] == tg` 逐字包含 `quote`（禁止跨字段或跨 `after` 索引位置替代）。
  - 测试：`test_delta_confirmed_milestone_round_trip`（L2604–L2631）新增端到端用例：
    1) rev1 `"title":"\u0041","from_state":"A"` 引 `title` 的 `\u0041` → rev2 交换为 `"title":"A","from_state":"\u0041"` → 断言 `REQ-01` 进入 `delta_current` 且不在 `inherited`；
    2) rev1 `"after":["\u004d1","M1"]` 引 `after[0]` 的 `\u004d1` → rev2 交换为 `"after":["M1","\u004d1"]` → 断言 `REQ-02` 进入 `delta_current` 且不在 `inherited`；
    3) 同时保留现有 `prefixABC` → `prefix\u0041BC` 正例（L2585–L2603）。
- **R16 P3（修正测试注释与新契约一致）**：
  - `tests/test_doc_review_run.py`（L2493）：注释更新为「提供 rev2 受信快照后仍可合法继承」，与 L2530/L2532 实际断言一致。

## 本轮已跑证据（供核对，无需重跑）

- `tests.test_doc_review_run`（16 tests）：exit 0
- `tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm tests.test_m6_review`（159 tests）：exit 0
- `git diff --check`：exit 0
- 行数：`doc_review.py=398/400`、`review_model.py=616/616`、`milestones.py=934/948`、`review_checks.py=1817/1817`

## 请输出

请按 P0 / P1 / P2 / P3 给出问题（若存在，请给具体文件行号、反例路径与最小修法），并给出 R16 全部 2 项（1 P1 + 1 P3）修复的契约核对表与明确结论（首行或末行写 `verdict: pass` 或 `verdict: fail`）。
