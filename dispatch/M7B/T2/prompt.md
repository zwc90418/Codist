# M7B T2：切片摘要、订阅集与真实历史回填（代码施工）

你是本仓 T2 worker。只做 `docs/M7B-IMPACT-ALIGNMENT-DESIGN.md` 的 T2 写集；不碰 PRD/ARCH/图纸/账本/评审/REGISTRY/Git。不调用 codex，不写 `report.md`（评审前只写 `draft-report.md`）。

## 必读

- 设计 §2.3、§3 T2、§4、§5
- `AGENTS.md`
- `drawings/DRW-0022.md` T02
- 当前源码：`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`drawing_registry.py`、`review_store.py`、`canonical.py`、`arch_schema.py`
- 现有测试：`tests/test_prd_revision.py`、`test_m6_review.py`、`test_review_debt_retro.py`、`test_arch_schema.py`、`test_arch_register.py`、`test_layers.py`、`test_prd_revision_scan.py`（若存在）

## 允许写

- `src/codist/slice_digest.py`（新建，domain，≤350 行）
- `src/codist/prd_revision.py`（净增 ≤0；把 `_changed_keys`/`_glossary_terms`/`impact_report`/`changed_refs` 迁入 `slice_digest.py`，原处再导出）
- `src/codist/review_checks.py`（净增 ≤0；`_check_pins` 的逐 pin 比对体换 `verify_upstream_pin`）
- `src/codist/arch_evidence.py`
- `src/codist/drawing_arch_pin.py`（余量 12；净增 ≤12）
- `docs/DRAWING-CODES.md`
- `docs/capability-baseline.json`
- `tests/test_code_capability_trace.py`
- `tests/test_slice_digest.py`（新建）
- `tests/test_slice_digest_backfill.py`（新建）
- `tests/fixtures/slice-digest/history-golden.json`（新建，脚本实算）
- `dispatch/M7B/T2/**`

**禁区**：`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`OWNERS.json`、`arch/ratchet*`、`src/codist/review_debt.py`、`review_store.py`、`arch_schema.py`、`closure_model.py`、`next*.py`、Git。

## 实施要点

1. **唯一入口** `verify_upstream_pin(kind, pinned_block, latest_block, subscription) -> PinVerdict`；`review_checks._check_pins`、`drawing_arch_pin._stale_applies`、`arch_evidence.check_prd_pin` 三处调用，不得保留第二套比对。
2. **四类 pin 口径**：
   - `prd`：顶层 `schema` + 订阅 REQ 规范体 + 正文命中的完整 glossary 词条 + 关联 AC 完整对象；`out_of_scope`/未引用术语只计自身条目，不污染全量。
   - `arch`：顶层 `schema` + 被消费模块映射行 + 所属组件（不含无关 `req_refs`）+ 完整 `layers` + 相关 `adrs[]` + `target_state` 相关行 + `technology[]`/`build_buy[]`（`tech` 命中项；未声明整表）。
   - `milestones`：严格相等，只比 pin `(rev,hash)` 与账本 `milestones.confirmed` 的 `(revision,plan_digest)`；不读工作区计划文件。
   - `drawing`：自身评审绑定整图 `drawing_hash`；跨图 `ref`/`depends_on` 用 `drawing_export_digest`（入口签名/解析链/目标任务完成契约）。
3. **订阅集写死**：图纸 `scope.req_refs + scope.ac_refs`；ARCH 组件 `req_refs` 并集 + 关联 AC；PRD 全集；里程碑整份计划。不得用评审报告 `coverage` 代替。
4. **`arch_evidence.check_prd_pin`**：已注册 ARCH 读两版 PRD 注册产物，订阅集取 ARCH 组件 `req_refs`；切片等价 `W_ARCH_PRD_BEHIND_CLEAN`，不等价 `E_ARCH_PRD_NOT_LATEST`；未注册候选仍走 `arch_schema.check_prd` 原规则（必须钉最新）。
5. **fail-closed**：未知 `kind`、非结构化快照、残缺旧快照、`pin_only` 外空订阅集一律 `equivalent=False`，保留原错误码（含 AC-154/c2）。
6. **历史回填**：`test_slice_digest_backfill.py` 遍历 `prd/PRD-0001.rev1..34.json` 与 `arch/ARCH-0001.rev3..25.md` 的相邻对，与**脚本实算**的 `history-golden.json` 逐项比对；文档不手写预期区间。对现存 `reviews/*.review.json` 只读跑一遍，断言通过/拒绝集合与改动前一致。
7. **余量**：`prd_revision.py`/`review_checks.py` 净增 ≤0，`drawing_arch_pin.py` ≤+12；`slice_digest.py` ≤350。`arch check` 若因 T0 未注册失败，记录真实前置错误，不修改 PRD/ARCH 绕过。

## 证据与验收

```text
py -3.12 -m unittest tests.test_slice_digest tests.test_slice_digest_backfill -v
py -3.12 -m unittest tests.test_m6_review tests.test_review_debt_retro tests.test_arch_schema tests.test_arch_register tests.test_prd_revision tests.test_layers -v
py -3.12 -m unittest discover -s tests -t .
py -3.12 -m codist.arch check arch/ARCH-0001.md
```

- 每条 `run/01..04-*.out` + exit code；全量若仍有 T0 未注册失败，逐条归因，不能把 T0 的 58 条算成 T2 代码失败。
- 不改 Git；完成写 `dispatch/M7B/T2/draft-report.md`，列改前/后行数、测试真实结果、未决项；回复 `T2_DONE` 或 `BLOCKED`。
