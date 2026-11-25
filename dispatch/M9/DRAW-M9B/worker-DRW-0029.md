已完成 `DRW-0029` 图纸草稿与交付报告（`STATUS: done`）。

### 结论与产物

- **图纸草稿**：[DRW-0029.draft.md](file:///F:/codist/dispatch/M9/DRAW-M9B/DRW-0029.draft.md)（按 [README.md](file:///F:/codist/dispatch/M9/DRAW-M9B/README.md#L80-L87) §7 规矩不写入 `drawings/`，纯 LF 无 BOM，95934 字节，1690 行，`codist/drawing@7`，未写 `confirmation`）。
- **交付报告**：[report-DRW-0029.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0029.md)（首行 `STATUS: done`，含完整任务/AC 绑定与 `--stage list` 实测 JSON）。
- **钉值**：`PRD-0001` rev40（`54fae0af…`）、`ARCH-0001` rev42（`5c93037d…`，取自 [REGISTRY.json](file:///F:/codist/arch/REGISTRY.json#L892-L914) 最新条目；`supervisor_judge` / `supervisor_authority` / `supervisor_converge` 均已登记为 `planned` / `domain`）。
- **分工边界**：`REQ-11` 仅覆盖 `AC-16`（判断接口）与授权裁决三层落账，`AC-17` / `AC-45`（会话交接）明确归 `DRW-0030`。

### 任务分解（5 任务，覆盖 12 条 AC）

| 任务 | kind | 模块（层） | 绑定 REQ / AC |
|---|---|---|---|
| T01 | `build` | `supervisor_judge`（`domain`）、`supervisor`（`cli`） | `REQ-11` / `AC-16`、`REQ-08` / `AC-13` |
| T02 | `build` | `supervisor_authority`（`domain`） | `REQ-178` / `AC-204/c1` |
| T03 | `build` | `supervisor_authority`（`domain`）、`supervisor`（`cli`） | `REQ-178` / `AC-204/c2–c5`、`REQ-11` |
| T04 | `build` | `supervisor_converge`（`domain`） | `REQ-179` / `AC-205/c1,c2,c5` |
| T05 | `integration` | `supervisor_converge`（`domain`）、`supervisor`（`cli`） | `REQ-179` / `AC-205/c3,c4` + `EP-01`–`EP-06` 回归 |

### `--stage list` 实测验收

- 命令：`py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0029.draft.md --json`
- 退出码：`2`
- Finding 计数：图纸自身错误 **0 条**；仅剩督导侧注册前占位 `E_PLACEHOLDER_MISSING`（`block`: 1）与最终集成任务豁免 `W_ARTIFACT_UNUSED_EXEMPT`（`warn`: 1）。
- 待 ARCH 裁定：`none`。
