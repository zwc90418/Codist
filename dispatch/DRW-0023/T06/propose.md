# DRW-0023 rev4 / T06：`propose(repair)`

**结论：T06 停在 §5 SKIP_EVENT 与 AC-191 的 L1/L2 接线边界，不申请验收。**

1. **D-03 所指事件不存在。** `src/codist/flow_model.py:86` 的任务跳过事实是 `task.skipped`；`src/codist/dispatch.py:33` 的 `DEFERRED` 对应 `dispatch.deferred`（派发结果），不是任务跳过。`src/codist/ledger_shapes.py:162` 只登记了 `task.skipped`，没有 `resume_after`；`src/codist/ledger_core.py:821` 的深校验还有独立字段闭集。仅改 T06 已登记的 `flow_model.py` 无法让真实账本接受该事件字段。给测试注入未通过账本校验的事件不算 AC-191 通过。
2. **L1/L2 缺生产接线授权。** `src/codist/ledger_view.py:333` 的 `build_tier` 只消费外部传入的 `resume_hints`，默认空；`src/codist/ledger.py:45` 的 CLI 没有传入它。单测手塞提示只能证明显示，不证明依赖验收后立即高亮或恢复、过期后滚出。`ledger_view.py` 在 T05 登记创建，但不在 T06 rev4 的 `modified`。

## 请求督导裁定

- 确认沿用 REQ-40 的 `task.skipped(kind=deferred)` 作为唯一跳过事实，将 D-03 中的 `dispatch.skipped` 改为该事件，并为 T06 补登 `src/codist/ledger_shapes.py`、`src/codist/ledger_core.py` 与 `src/codist/ledger_view.py`。前两个文件负责兼容既有缺省记录的账本契约，后者把账本事实接到 L1/L2。请同时确认 W-07 的同图任务成员校验入口，使不存在的 `resume_after` 得到规定的 `E_FIELD_OUT_OF_RANGE`；仅靠字段类型检查无法判定成员关系。
- 若 `dispatch.skipped` 确为新事件，请先明确它与现有 `task.skipped` 的权威归属、历史兼容及真实写入入口，并补登所需文件。不在本轮自行增加第二份跳过事实。

## 已取得证据（非验收回执）

- C-01：在模块与测试均未创建时，从仓库根设置 `PYTHONPATH=src`，执行 `py -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume`，退出 1，`ModuleNotFoundError: No module named 'tests.test_deferred_resume'`；rev4 明确允许该红态。
- 只读形状探针：用 `drawing_id=DRW-0023, task_id=T01, kind=deferred, capability_ref=cap, reason=later` 调用 `ledger_core.validate_payload`。旧 `task.skipped` 通过；加 `resume_after=T02` 后拒绝，返回 `E_SEGMENT_TAMPERED`（字段未登记）；同样字段用于 `dispatch.skipped` 也被拒绝，返回 `E_SEGMENT_TAMPERED`（事件形状未登记）。
- 架构基线：`py -m codist.arch check arch/ARCH-0001.md` 退出 0；6 条 `W_ARCH_PLANNED_MATERIALIZED`，另有 3 条既有 ratchet 和 1 条预算告警。第 7 条是交付后预期，不是现状。
- 未执行 C-02/C-03 与自评审；保留空 `report.md`。本轮仅新增本提案，未修改实现、图纸、账本、评审或 Git。
