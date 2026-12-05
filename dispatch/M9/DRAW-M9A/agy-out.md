已完成 M9a 图纸草稿 [DRW-0025.md](file:///F:/codist/drawings/DRW-0025.md)（6 个任务，未注册）与回执产物。

### 结论

- **图纸标识**：`DRW-0025` rev1（`codist/drawing@7`，钉 `PRD-0001` rev39 与 `ARCH-0001` rev33，`drawing_hash = 25956827e21c98a181439002964e879ad30750c90ffa28306bf8abf8b272c4d0`）。
- **任务与 REQ/AC 绑定（6 任务）**：

| 任务 | 依赖 | 主要落地文件（`src/codist/`） | 承接 REQ / AC |
|---|---|---|---|
| `T01` | — | `supervisor.py`、`supervisor_config.py`；薄改 `agents_config.py`（≤400 行等量替换）、`config.py`、`codes.py`、`docs/DRAWING-CODES.md` | `REQ-176`（配置面）、`REQ-172`（CLI 面） / `AC-202`（证 `c1`） |
| `T02` | `T01` | `supervisor_loop.py`（+ `supervisor.py` `run`/`logs`） | `REQ-172` / `AC-198`（证 `c1` 与日志/空转） |
| `T03` | `T02` | `supervisor_reconcile.py`（+ `supervisor_loop.py` 冷启动首轮） | `REQ-172` / `AC-198`（收口 `c1`/`c2`/`c3`） |
| `T04` | `T01` | `supervisor_queue.py`（+ `supervisor.py` `queue add\|drop\|list`） | `REQ-173` / `AC-199`（`c1`/`c2`/`c3`） |
| `T05` | `T01`, `T02` | `supervisor_wake.py`（+ `supervisor.py` `wait`、`supervisor_loop.py` tick） | `REQ-174` / `AC-200`（`c1`/`c2`/`c3`） |
| `T06` | `T01` | `supervisor_budget.py`（+ `supervisor.py` `intervene`） | `REQ-176` / `AC-202`（收口 `c1`/`c2`/`c3`） |

### `--stage list` 验收结果

- 命令：`py -X utf8 -m codist.drawing check --stage list drawings/DRW-0025.md --json`
- **Exit code**：`2`（原始输出见 [01-drawing-check-list.out](file:///F:/codist/dispatch/M9/DRAW-M9A/run/01-drawing-check-list.out)）
- **图纸本体 block**：`0` 条（schema、键名、REQ/AC 12 个 case 覆盖、ARCH pin、层依赖方向、接线可达、红绿步与机器断言、禁写集、任务图全部通过）。
- **剩余 3 条外部前置 block（均位于本轮禁写路径，需督导/评审通道后续补齐）**：
  - `E_DRY_RUN_MISSING`（`dispatch\DRW-0025\dry-run.md`，预期由督导补干跑）
  - `E_DECISION_MISSING`（`/prd`：`reviews/PRD-0001.rev39.review.json` 尚未落盘，目前仅有 `placeholder.json`）
  - `E_PLACEHOLDER_MISSING`（`/`：`reviews/DRW-0025.rev1.placeholder.json` 或 `review.json` 尚未落盘）
- **Warn**：4 条 `W_ARTIFACT_UNUSED_EXEMPT`（`T03/D-01`、`T04/D-01`、`T05/D-01`、`T06/D-01` 同任务/M9b 消费豁免）。

### 产物索引

- [drawings/DRW-0025.md](file:///F:/codist/drawings/DRW-0025.md)
- [dispatch/M9/DRAW-M9A/report.md](file:///F:/codist/dispatch/M9/DRAW-M9A/report.md)（首行 `STATUS: done`）
- [dispatch/M9/DRAW-M9A/receipt.md](file:///F:/codist/dispatch/M9/DRAW-M9A/receipt.md)
- [dispatch/M9/DRAW-M9A/gates.log](file:///F:/codist/dispatch/M9/DRAW-M9A/gates.log)
