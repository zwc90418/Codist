**结论：DRW-0058/T03 修复 R1 已完成，评审 4 P1 + 4 P2 全部关闭，交付收据已落盘 [report-r2.md](file:///F:/codist/dispatch/DRW-0058/T03/report-r2.md)（`STATUS: done`）。**

### 核心改动（严格限定在写集内）

| 项 | 改动摘要 | 落点 |
| --- | --- | --- |
| **P1-1** | 派发准备期通过 `select_cross_dispatch_prior(..., persist=True)` 原子持久化 `dispatch-runs/<dispatch_id>.json`（锚定 `ledger_head_seq`/`ledger_head_hash`，禁止对已进账或已有报告的派发事后补写）；受理只认该运行证据并与重算五字段逐项核对，提交字段仅作断言；原 C-06 事后补填改为拒绝用例并补真绑定正例 | [cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py#L376-L560)、[dispatch.py](file:///F:/codist/src/codist/dispatch.py#L762-L786) |
| **P1-2** | 公开 `select_prior`/`verify_prior_continuity`/`select_cross_dispatch_prior`/`verify_cross_dispatch_prior` 移除 `events=` 参数，强制自读已验证账本；快照复用收私有为 `_verify_prior_with_events` | [cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py#L480-L573)、[submit.py](file:///F:/codist/src/codist/submit.py#L698-L709) |
| **P1-3** | 分离 `eligible`（需 `requested`+`started`+`ended` 完整）与 `all_task_seqs`（当前派发序号），半截派发传作 `dispatch_id` 也不得选中其磁盘报告 | [cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py#L50-L53)、[cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py#L167-L199) |
| **P1-4** | `accept_code` 仅对图纸声明 `REQ-202`、存在持久化跨派发绑定、或提交显式带前报断言字段的任务启用核验；旧任务与无前报首轮按原语义受理，已用真实 `supervisor_wake`/`supervisor` 提交形状覆盖 | [cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py#L95-L118)、[submit.py](file:///F:/codist/src/codist/submit.py#L744-L760) |
| **P2-1** | `_read_markers` 移除 `.review.json`/`.placeholder.json` 后缀跳过，按 `codist/review@2` + `type="code"` + `candidate.json` 识别 `reviews/RV-d2.review.json` | [cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py#L201-L221) |
| **P2-2** | `accept_code` 在 `store.locked()` 受理边界经 `recheck_cross_dispatch_prior` 复核前报摘要与最新轮次，检出替换与新轮次/新派发竞态 | [cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py#L576-L597)、[submit.py](file:///F:/codist/src/codist/submit.py#L712-L781) |
| **P2-3** | `_CodedDispatchError(DispatchError)` 透传结构化 `.code`，C-07/C-08 及边界测试直接断言 `exception.code` | [dispatch.py](file:///F:/codist/src/codist/dispatch.py#L754-L786) |
| **P2-4** | 移除 `_validate_prior_summary` 中 `assert`，`prior.path=null` 显式报 `E_FIELD_OUT_OF_RANGE`（覆盖公开受理入口与绑定文件） | [cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py#L139-L158) |

### 行数与验证

- **行数**：[cross_dispatch_prior.py](file:///F:/codist/src/codist/cross_dispatch_prior.py) **597/600**、[dispatch.py](file:///F:/codist/src/codist/dispatch.py) **826/900**、[submit.py](file:///F:/codist/src/codist/submit.py) **782/800**、[test_m10_cross_dispatch.py](file:///F:/codist/tests/test_m10_cross_dispatch.py) **845**。
- **测试**：`test_m10_cross_dispatch` **14/14**、`test_dispatch_events` + `test_submit_review_report` **53/53**、`test_code_bundle` + `test_m10_gate_consistency` **10/10**（合跑 **77/77 OK**，退出码 0）；`git diff --check` 退出码 **0**。
- **`arch check`**：零越层/零环依赖/零函数超限；红项仅既有 `gate_pairing_core`/`closure_red_receipt` 未归层、共享工作区并行 `review_checks.py` 与本任务三文件棘轮增长（已按要求未动 ARCH/ledger/commit/自发评审）。
