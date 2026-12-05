已完成 `DRW-0030` 图纸草稿与交付报告。

### 结论与产物

- **图纸草稿**：[DRW-0030.draft.md](file:///F:/codist/dispatch/M9/DRAW-M9B/DRW-0030.draft.md)（纯 LF、无 BOM、85,977 字节、1,429 行；依 [README.md](file:///F:/codist/dispatch/M9/DRAW-M9B/README.md#L82-L84) §7 硬规矩落盘于 `dispatch/M9/DRAW-M9B/DRW-0030.draft.md` 而非 `drawings/`，待督导补齐占位与干跑后移入注册）。
- **交付报告**：[report-DRW-0030.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0030.md)（首行 `STATUS: done`）。
- **钉版**：`PRD-0001` rev40（`54fae0aff72f32e36cdd1bfa88491ec106980b3c5c6408368ec4cfddf70284cd`）、`ARCH-0001` rev42（`5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`），未写 `confirmation`。

### 任务与验收绑定（4 任务 / 8 个 PRD AC case）

| 任务 | kind | 模块（层） | 依赖 | 覆盖需求 / AC |
|---|---|---|---|---|
| `T01` | `build` | `supervisor_lease`（`io`）、`supervisor`（`cli`） | `[]` | `REQ-180` / `AC-206` c1, c2 |
| `T02` | `build` | `supervisor_handover`（`domain`）、`supervisor`（`cli`） | `["T01"]` | `REQ-180` / `AC-206` c3, c4（兜住 `AC-17`/`AC-45`） |
| `T03` | `build` | `supervisor_adhoc`（`service`）、`supervisor`（`cli`） | `["T01", "DRW-0025/T05"]` | `REQ-181` / `AC-207` c1, c2, c4 |
| `T04` | `integration` | `supervisor_adhoc`（`service`）、`supervisor`（`cli`） | `["T01", "T02", "T03", "DRW-0025/T04", "DRW-0025/T05"]` | `REQ-181` / `AC-207` c3, c4 + 全图回归 `EP-01`–`EP-06` |

### `--stage list` 实测验收

```text
py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0030.draft.md --json
EXIT_CODE=2
```

- `E_PLACEHOLDER_MISSING`（`block`）：`1`（督导侧注册前占位/评审记录，本轮禁止触碰 `reviews/`；移入 `drawings/DRW-0030.md` 后将按预期出现督导侧 `E_DRY_RUN_MISSING`）。
- `W_ARTIFACT_UNUSED_EXEMPT`（`warn`）：`1`（最终集成任务 `T04/D-01` 的合规 `not_consumed` 豁免）。
- schema / 键名 / REQ 引用 / AC 绑定与 case 点名 / 模块映射 / 分层 / handover / 跨图依赖 / 禁写集 / 任务图 / 接线错误：**0 条**。
- **待 ARCH 裁定**：`none`（4 个模块均已在 `ARCH-0001` rev42 中登记，零新造模块 id）。
