已完成 DRW-0056/T02 R21 续跑并落盘收据 [report-r21.md](file:///F:/codist/dispatch/DRW-0056/T02/report-r21.md)（`STATUS: done`）。

### 1. 夹具根因与修复（非 P2-1 实现缺陷）

- **根因**：[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L3380-L3444) 原 `sh_max_prompt = sh_min_hdr + TRANSPORT_WRAPPER_RESERVE + 380` 与 `doc_review._execute_shards` 内部 `min_hdr`（空 `assigned`）存在 18 字节差，首轮 `body_budget=398` 触发 8 字节超限后按 `(body_budget + 3) // 4` 缩减到 `298`，令 `shard 2`（字节 `27..320`）落入 `"REQ-01"` 却在 M1 `"QMARK"`（字节 329）前截断，`_sh_ans` 抛 `StopIteration`。
- **修复**：
  - 调整 `sh_max_prompt` 增量至 `+ 480`（收敛后 `shard 2` 为字节 `27..395`，仅含 M1 + `REQ-01` + 单个 `QMARK`，M2 `QMARK` 落在后续分片，与 `start_byte/end_byte` 一致）；
  - `_sh_ans` 改为显式 `self.assertTrue(q_lns, ...)`，并补充跨分片改 M1 `QMARK` 进 `delta_current` 反例与另一分片含 `QMARK` 断言；
  - `_parse_prompt_meta`（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L894-L900)）按同行号拼接，与 `doc_review._score_shard_items` 对齐。

### 2. R21 四条 P1 真实入口正反双向断言核验

| P1 项 | 实现位置 | 真实入口回归断言 | 状态 |
|---|---|---|---|
| **P1-1 散文迁移（含混合命中）** | [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1709-L1740), [L1809-L1812](file:///F:/codist/src/codist/review_checks.py#L1809-L1812) | `DocReviewRun._assert_r21_evidence_regressions`（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L3193-L3252)）：`pr_in2_dup` / `pr_in2_ok` / `pr_in2_keep` + 补齐混合命中真实入口 `pr_res1_mix` → `pr_in2_mix_dup` / `pr_in2_mix_ok` / `pr_in2_mix_keep` | 通过 |
| **P1-2 上游 160 字符截断绑定** | [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1417-L1419), [L1661-L1696](file:///F:/codist/src/codist/review_checks.py#L1661-L1696) | `DocReviewRun._assert_r21_evidence_regressions`（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L3254-L3323)）：`tr_res1` → `tr_in2`（反）与 `tr_ok_res1` → `tr_ok_in2`（正） | 通过 |
| **P1-3 历史正文 CRLF / 裸 CR** | [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1451-L1459), [L1752-L1759](file:///F:/codist/src/codist/review_checks.py#L1752-L1759) | `DocReviewRun._assert_r21_evidence_regressions`（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L3325-L3378)）：CRLF 与 CR 各双向三代图纸 `in_d3_neg` / `in_p3_pos` + 上游 `_reg_material` | 通过 |
| **P1-4 重复 `id` 进 `delta_current` + 分流** | [review_checks.py](file:///F:/codist/src/codist/review_checks.py#L1607-L1633), [L1797-L1822](file:///F:/codist/src/codist/review_checks.py#L1797-L1822) | `DocReviewRun.test_delta_confirmed_milestone_round_trip` `5b)`（[test_doc_review_run.py](file:///F:/codist/tests/test_doc_review_run.py#L2773-L2843)）：`did_in2_swap` / `did_in2_keep` / `did_in2_col` / `ml_in2_dup_tgt*` + `doc_review.run_document_review` 实派断言 | 通过 |

### 3. 验证与约束

- `tests.test_doc_review_run`：`Ran 16 tests in 12.437s — OK`（退出码 `0`）
- 6 个关联回归套件：`Ran 159 tests in 4.019s — OK`（退出码 `0`）
- `git diff --check -- src/codist/review_checks.py tests/test_doc_review_run.py dispatch/DRW-0056/T02/report-r21.md`：退出码 `0`
- 行数：[review_checks.py](file:///F:/codist/src/codist/review_checks.py) **1999 / 2000**；未 commit，未碰 0058 文件及 ARCH/账本/图纸/PRD。
