<!-- preflight: task=DRW-0030/rev2 drawing=DRW-0030 stage=amend write=dispatch/M9/DRAW-M9B/DRW-0030.draft.md -->

# DRW-0030 rev2 amend：把 `AC-17` / `AC-45` 写进 T02 的 `traces.ac_refs`

## 为什么

`closure check --milestone M9` 报：

```
E_MILESTONE_NOT_READY [L0] AC-17: AC-17 没有被任何已注册图的任务 traces.ac_refs 认领
E_MILESTONE_NOT_READY [L0] AC-45: AC-45 没有被任何已注册图的任务 traces.ac_refs 认领
```

`REQ-11` 的这两条人工判据（会话交接语义）我在分工上指到本图的 T02，但 T02 的 `traces.ac_refs` 只写了 `AC-206` 的 c3/c4。
**分工写在派工书里不算，写进图纸 `traces` 才算**（OPS-LOG §53.2 的第 3 条，D-CH28）。

## 只做三件事（`dispatch/M9/DRAW-M9B/DRW-0030.draft.md`）

1. 机器块 `"revision": 1` → `"revision": 2`；新增一节 `## rev2 变更说明` 说明这次只补 trace 绑定（写在正文 §5 之前即可）。
2. `tasks[?task_id="T02"].traces.ac_refs` 追加 `"AC-17"` 与 `"AC-45"`（保持原有 `AC-206` 不变，顺序统一为 `AC-17, AC-45, AC-206`）。
3. `tasks[?task_id="T02"].done_when`（或 `expected`）里补一句：交接除单测外必须产出
   `dispatch/DRW-0030/T02/manual-ac17-ac45.md`（人工记录：谁交给谁、为什么、接班者能否读回判断摘要）。

**别的字段一个都不许动**：不改任何 `steps[]`、`run.cmd`、`must_not`、禁写集、`scope`、pin、模块表。

## 钉值保持

`architecture.arch` 仍是 rev42（`5c93037d…`）——注册 rev2 时我不要求重钉（`drawing_arch_pin` 只比 revision 是否有影响面）。
若 `--stage list` 报 `E_ARCH_PIN_HASH`，再按 `arch/REGISTRY.json` 最新一条（现为 rev43）重钉并说明。

## 验收

```powershell
cd F:\codist; $env:PYTHONPATH="F:\codist\src"; $env:PYTHONIOENCODING="utf-8"
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0030.draft.md --json
py -X utf8 dispatch/M9/drawing_info.py dispatch/M9/DRAW-M9B/DRW-0030.draft.md
```

期望：`--stage list` 只剩 `E_PLACEHOLDER_MISSING` 与 `W_ARTIFACT_UNUSED_EXEMPT` 两条（与 rev1 相同），
`drawing_info` 显示 `revision 2` 与新的 hash。

## 不许

不改 `drawings/`（注册由督导做）、不跑套件、不写 Git、不动 `prd/ arch/ ledger/ reviews/ reqdiscuss/ src/ tests/`。

## 交付

`dispatch/M9/DRAW-M9B/report-DRW-0030-rev2.md`：首行 `STATUS: done`，含新 hash、改了哪三处、`--stage list` 的 finding 计数。
