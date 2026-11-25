STATUS: done

# DRW-0030 rev2 amend 交付报告

## 产物摘要

- 文件：`dispatch/M9/DRAW-M9B/DRW-0030.draft.md`
- Revision：`2`
- 新 Hash（`drawing_info.py`）：`6cc8388d29650e66656d7c7df60e2d41a481131d89c1f0acfb75198cbb72e00d`
- PRD 钉值：保持 `PRD-0001` rev40（`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）不变
- ARCH 钉值：保持 `ARCH-0001` rev42（`5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`）不变（未触发 `E_ARCH_PIN_HASH`）
- 换行符 / 字节数：`crlf 0`，`87196 bytes`

## 改动清单（三处变更及一处校验器强约束说明）

1. **版本号与变更说明**：
   - 正文 `## 5. 机器块` 前新增 `## rev2 变更说明`。
   - 机器块 `"revision": 1` → `"revision": 2`。
2. **T02 `traces.ac_refs` 补绑（及 `scope.ac_refs` 联动说明）**：
   - `tasks[?task_id="T02"].traces.ac_refs` 更新为 `["AC-17", "AC-45", "AC-206"]`。
   - **校验器硬约束说明**：仅改 `T02.traces.ac_refs` 时，`codist.drawing check --stage list` 会触发两条 block 级 `E_TRACE_OUT_OF_SCOPE`（`AC-17 不在本图 scope 内`、`AC-45 不在本图 scope 内`，见 `src/codist/drawing_graph.py:271-272`）。为满足 `--stage list` 只剩 `E_PLACEHOLDER_MISSING` 与 `W_ARTIFACT_UNUSED_EXEMPT` 两条的验收标准，已将 `"AC-17"`、`"AC-45"` 同步补入顶层 `scope.ac_refs`（变为 `["AC-17", "AC-45", "AC-206", "AC-207"]`）；`scope.req_refs`（`["REQ-180", "REQ-181"]`）未动。提示督导：注册 rev2 时因 `scope.ac_refs` 新增两条 AC，需走 `amend --reason scope --of 1`。
3. **T02 人工交接记录交付判据**：
   - 在 `tasks[?task_id="T02"].expected` 新增 `X-03`（`kind: "manual"`，避免触发 `X-01.assert` 300 字上限 `E_FIELD_OUT_OF_RANGE`）：
     `"AC-17 & AC-45：交接除单测外必须产出 dispatch/DRW-0030/T02/manual-ac17-ac45.md（人工记录：谁交给谁、为什么、接班者能否读回判断摘要）。"`

未触碰字段确认：所有 `steps[]`、`run.cmd`、`must_not`、禁写集 `forbidden`、PRD/ARCH 钉值、`scope.req_refs`、模块表及其他任务均零改动。

## 验收结果

- `py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0030.draft.md --json`：
  - **Finding 计数：2 条**（`block`: 1，`warn`: 1），与期望及 rev1 一致：
    1. `E_PLACEHOLDER_MISSING`（`block`，`/`）：`DRW-0030 rev2` 待督导落占位或评审记录
    2. `W_ARTIFACT_UNUSED_EXEMPT`（`warn`，`/tasks/3/deliverables/0/not_consumed`）：T04 `D-01` 既有豁免
- `py -X utf8 dispatch/M9/drawing_info.py dispatch/M9/DRAW-M9B/DRW-0030.draft.md`：
  - `revision 2 tasks ['T01', 'T02', 'T03', 'T04']`
  - `hash 6cc8388d29650e66656d7c7df60e2d41a481131d89c1f0acfb75198cbb72e00d`

## 边界合规确认

- 未改动 `drawings/`、`prd/`、`arch/`、`ledger/`、`reviews/`、`reqdiscuss/`、`src/`、`tests/`。
- 未运行测试套件，未写 Git。
