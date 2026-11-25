已完成 `DRW-0030` rev2 amend 与验收，交付报告已写入 [report-DRW-0030-rev2.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0030-rev2.md)。

### 结论与关键指标

| 项 | 结果 |
|---|---|
| 图纸草稿 | [DRW-0030.draft.md](file:///F:/codist/dispatch/M9/DRAW-M9B/DRW-0030.draft.md) |
| Revision / 新 Hash | `revision 2` / `6cc8388d29650e66656d7c7df60e2d41a481131d89c1f0acfb75198cbb72e00d` |
| ARCH 钉值 | 保持 `ARCH-0001` rev42（`5c93037d…`），未报 `E_ARCH_PIN_HASH` |
| `--stage list` findings | **2 条**（`block`: 1 `E_PLACEHOLDER_MISSING`；`warn`: 1 `W_ARTIFACT_UNUSED_EXEMPT`），与 rev1 一致 |

### 改动说明

1. 正文 `## 5. 机器块` 前新增 `## rev2 变更说明`，机器块 `"revision"` 由 `1` 改为 `2`。
2. `T02.traces.ac_refs` 更新为 `["AC-17", "AC-45", "AC-206"]`。
   - **校验器约束提示**：因 [drawing_graph.py](file:///F:/codist/src/codist/drawing_graph.py#L271-L272) 强约束 `tasks[].traces.ac_refs ⊆ scope.ac_refs`（否则报两条 `E_TRACE_OUT_OF_SCOPE` block），已同步将 `"AC-17"`、`"AC-45"` 补入 `scope.ac_refs`（`scope.req_refs` 未动）；注册 rev2 时需使用 `amend --reason scope --of 1`。
3. `T02.expected` 新增 `X-03`（`kind: "manual"`，避免 `X-01.assert` 触发 300 字上限 `E_FIELD_OUT_OF_RANGE`），要求交接除单测外产出 `dispatch/DRW-0030/T02/manual-ac17-ac45.md`（人工记录：谁交给谁、为什么、接班者能否读回判断摘要）。

其余 `steps[]`、`run.cmd`、`must_not`、禁写集、钉值、模块表均未改动；未触碰 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`src/`、`tests/`，未跑测试套件，未写 Git。
