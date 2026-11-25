**已完成** `DRW-0026` 草稿两处结构修订与 `--stage list` 验收，报告已落盘。

### 1. 产物
- 修订草稿：[DRW-0026.draft.md](file:///F:/codist/dispatch/M9/DRAW-M9B/DRW-0026.draft.md)（UTF-8 纯 LF 无 BOM，未写 `drawings/`、未注册、未动 Git）
- 修订报告：[report-DRW-0026-fix.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0026-fix.md)（首行 `STATUS: done`）

### 2. 改动摘要与新 Pin 值
- **ARCH 重钉 rev42**：实时取自 `arch/REGISTRY.json`（seq 446）
  - `revision`: `42`
  - `hash`: `5c93037d26c2614a4ec73a629a104c32bc14f8a2f1159209b9937cea7d16dbf6`
  - 正文导语、§1 范围表与 §4 风险表同步对齐 rev42。
- **落入 `ledger_query` 并收敛 `ledger_view`**：
  - `architecture.modules[]` 追加 `ledger_query`（`layer: "service"`、`path_prefix: "src/codist/ledger_query.py"`），明确承接 `ledger query` 四项过滤、紧凑摘要与归档收据路径、L3 历史投影与 L4 收口清债投影（不加载/整扫归档正文）。
  - T01/T02 将上述过滤、摘要与 L3/L4 投影计算交付挪至 `src/codist/ledger_query.py`（T01 新建，T02 扩展；`W-02` 指向 `ledger_query#LedgerQuery`）；`src/codist/ledger_view.py` 仅保留 `--tier 3|4` 投影入口与 canonical 渲染转发；`src/codist/ledger.py` 保留 `query` 与 `view --tier 3|4` CLI 入口。
  - **不变项**：仍为 3 个任务（`T01`/`T02`/`T03`）、`steps[].run.cmd` 全部逐字未改、`scope.req_refs` 仍仅 `REQ-169`、禁写集未改。

### 3. `--stage list` 验收结果
执行 `py -X utf8 -m codist.drawing check --stage list dispatch/M9/DRAW-M9B/DRW-0026.draft.md --json`（退出码 `2`）：

| code | severity | count | 说明 |
|---|---|---:|---|
| `E_PLACEHOLDER_MISSING` | `block` | 1 | 督导侧评审占位/记录（本轮不写 `reviews/`） |
| `W_ARTIFACT_UNUSED_EXEMPT` | `warn` | 1 | T03 终态集成交付物合规豁免 |
| 其余所有检查码（含 `E_DRY_RUN_MISSING`、`E_ARCH_PIN_HASH`、`E_ARCH_MODULE_UNMAPPED`、`E_AC_NOT_EXECUTED`、`E_LINE_BUDGET` 等） | — | 0 | 全部清零 |

### 4. `ledger_view` 剩余交付不增行方案（已写入 `order_reason`）
- `src/codist/ledger_view.py`（当前 400/400 行）剩余变更仅为：并入已有第 11 行 `import ledger_query`（+0 行）、原地更新 `TIERS = (1, 2, 3, 4)` 与报错文案（+0 行）、以及 `build_tier` 内 2–3 行 `tier in (3, 4)` 薄转发。
- 施工按「**等量替换或先腾再增**」执行：优先将 L1–L4 共用的 `_moment`（8 行）与已验证只读事件加载（4 行）迁至 `ledger_query` 复用（净腾 ~10 行后再接转发，回落至 ~392 行）；即使不做跨文件提取，原地合并 `build_tier` 签名与 `pins` 组装亦可腾出 5 行，严格保持 ≤400 行不增行。
