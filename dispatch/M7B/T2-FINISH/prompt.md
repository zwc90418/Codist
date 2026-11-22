# M7B T2-FINISH：收完 T2（切片摘要与历史回填）

你是 T2 收尾 worker。上一轮 T2 已写出 `src/codist/slice_digest.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/` 和 `arch_evidence/prd_revision/review_checks/drawing_arch_pin` 改动，但没有完成测试/报告，且 `tests.test_slice_digest.SliceDigest.test_c3` 报 `arch_register._load_pinned_prd` 不存在。本轮只收尾 T2：**不重写已正确部分，不碰 T1/T0/PRD/ARCH/图纸/账本/评审/REGISTRY/Git**。

## 必读

- 设计 §2.3、§3 T2
- `dispatch/M7B/T2/prompt.md`
- 当前 T2 代码与测试（以工作树为准）
- T1-FIX 后的 `arch_register.py` / `plan_inputs.py` / `closure.py`（不要改 T1 文件，只适配调用）
- `tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/`

## 允许写

- T2 写集：`src/codist/slice_digest.py`、`prd_revision.py`（净增 ≤0）、`review_checks.py`（净增 ≤0）、`arch_evidence.py`、`drawing_arch_pin.py`（≤+12）、`docs/DRAWING-CODES.md`、`docs/capability-baseline.json`、`tests/test_code_capability_trace.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/**`
- `dispatch/M7B/T2-FINISH/**`、`dispatch/M7B/T2/draft-report.md`

**禁区**：T1/T0 文件（`debt_due.py`、`arch_clock.py`、`arch_layers.py`、`arch_review.py`、`arch_register.py`、`plan_inputs.py`、`closure.py`、`declarations.py`、`drawing_checks.py`、`drawing_registry.py` 等）、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`OWNERS.json`、`arch/ratchet*`、Git。

## 收尾要求

1. 修 `test_c3`：按**实际存在的** T2 入口断言（`arch_evidence.check_prd_pin` / `slice_digest.verify_upstream_pin`），不要调用不存在的 `_load_pinned_prd`；若实现缺入口，补在 T2 写集内的 `arch_evidence.py`，不碰 `arch_register.py`。
2. 逐项核对设计 T2：
   - `verify_upstream_pin` 唯一入口；`review_checks`/`drawing_arch_pin`/`arch_evidence` 三处调用；
   - 四类 pin 口径与订阅集表；`out_of_scope` 不污染；
   - 里程碑严格 `(rev,plan_digest)`；图纸 `drawing_export_digest`；
   - fail-closed 未知/残缺/空订阅集；
   - `history-golden.json` 真实脚本实算，不手写区间；对现存 `reviews/*.review.json` 只读回归；
   - 零余量文件净增 ≤0（`prd_revision`/`review_checks`），`drawing_arch_pin` ≤+12，`slice_digest` ≤350。
3. 跑并落盘：
   ```text
   py -3.12 -m unittest tests.test_slice_digest tests.test_slice_digest_backfill -v
   py -3.12 -m unittest tests.test_m6_review tests.test_review_debt_retro tests.test_arch_schema tests.test_arch_register tests.test_prd_revision tests.test_layers -v
   py -3.12 -m unittest discover -s tests -t .
   py -3.12 -m codist.arch check arch/ARCH-0001.md
   ```
   全量失败按实数归因：T0 未注册 / T1-FIX 后旧测试 / T2 代码；不能把 T0/T1 的失败算成 T2 通过。
4. 更新 `dispatch/M7B/T2/draft-report.md`：改动清单、行数、测试真实结果、未决项；`STATUS: draft` 或 `blocked`，不得写 `report.md`。回复 `T2_DONE` 或 `BLOCKED`。
