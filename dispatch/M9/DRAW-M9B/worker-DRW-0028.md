已完成 `DRW-0028` 图纸草稿与交付报告（均纯 LF、无 BOM，未触碰 `drawings/`、`src/`、`tests/`、`prd/`、`arch/`、`ledger/`、`reviews/` 等禁区）：

- 图纸草稿：[DRW-0028.draft.md](file:///F:/codist/dispatch/M9/DRAW-M9B/DRW-0028.draft.md)（按 [README.md](file:///F:/codist/dispatch/M9/DRAW-M9B/README.md#L80-L87) §7 落盘于 `dispatch/M9/DRAW-M9B/`，未写入 `drawings/`）
- 交付报告：[report-DRW-0028.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0028.md)（首行 `STATUS: done`）

### 关键摘要

| 项 | 结果 |
|---|---|
| 钉值 | `PRD-0001` rev40（`54fae0aff72f…`）；`ARCH-0001` rev42（`5c93037d26c2…`）；`codist/drawing@7`；未写 `confirmation` |
| 任务与 AC 覆盖 | 4 任务（`T01`–`T03` `build`，`T04` `integration`），逐字覆盖 `REQ-175`/`AC-201`（`c1`–`c5`）与 `REQ-177`/`AC-203`（`c1`–`c4`）全 9 个 case |
| `--stage list` 验收 | 退出码 `2`；自身结构/REQ/AC/模块/分层/属主/跨图依赖/禁写集/接线错误 **0 条**；仅剩督导侧 `E_PLACEHOLDER_MISSING`（1，block）与 `T04/D-01` 的 `W_ARTIFACT_UNUSED_EXEMPT`（1，warn） |
| `DRW-0025` 前置与 `supervisor_wake.py` | `checklist.py` 的 `prerequisite` 闭集不含 `drawing_registered`（写会报 `E_PREREQUISITE_UNKNOWN`），改用 `REQ-36` 跨图依赖在 `T02`/`T03` 挂 `DRW-0025/T05`、`DRW-0025/T06`；`supervisor_wake.py` 列入 `forbidden` 零改动，本图不阻塞于 `DRW-0025 amend`（报告中已留档两处可选钩子候选） |
| 待 ARCH 裁定 | `none`（`supervisor_preview`/`supervisor_brief`/`supervisor`/`worker` 均已在 `ARCH-0001` rev42 登记） |

> 注：结束时观察到工作树中已有其他并发通道新建了 `drawings/DRW-0028.md`、`drawings/DRW-0028.rev1.json` 与 `reviews/DRW-0028.rev1.placeholder.json`，本轮未触碰这些文件，仅产出了上述两份文件。
