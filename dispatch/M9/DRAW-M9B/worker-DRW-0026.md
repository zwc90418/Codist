已完成 `DRW-0026` 草稿与交付报告（未注册、未碰受保护目录及 `src/`/`tests/`）：

- 图纸草稿：[DRW-0026.md](file:///F:/codist/drawings/DRW-0026.md)（纯 LF、无 BOM，`codist/drawing@7`，3 个任务 `T01`–`T03`，精确绑定 `REQ-169` / `AC-195` 三条 case 命令）
- 交付报告：[report-DRW-0026.md](file:///F:/codist/dispatch/M9/DRAW-M9B/report-DRW-0026.md)（首行 `STATUS: done`）

### 任务与验证摘要

| 任务 | kind | 模块（层） | 绑定 |
|---|---|---|---|
| T01 | `build` | `ledger_view`（`service`）、`ledger`（`cli`） | `REQ-169` / `AC-195` c1（`ledger query` 四过滤项 + `view --tier 3`，不加载/整扫归档正文） |
| T02 | `build` | `ledger_view`（`service`）、`ledger`（`cli`） | `REQ-169` / `AC-195` c2（`view --tier 4` 仅 `stage=close` 汇总七类欠账与未恢复 `deferred`，M8 不注入，无 P2 自豁免） |
| T03 | `integration` | `ledger_view`（`service`）、`ledger`（`cli`） | `REQ-169` / `AC-195` c3（`close` 夹具 `--tier 3`/`4` 可调、四层删缓存重算逐字节一致、对齐 `tests/test_ledger_view.py` 旧 `--tier 3` 探针） |

### `--stage list` 实测结果

- 退出码：`2`；图纸自身结构/引用/AC/接线/分层错误 **0 条**，仅剩 2 条督导侧注册前产物与 1 条合规 warn：
  - `E_DRY_RUN_MISSING`（block × 1）：待督导补 `dispatch/DRW-0026/dry-run.md`
  - `E_PLACEHOLDER_MISSING`（block × 1）：待督导落评审记录或占位（本轮禁碰 `reviews/`）
  - `W_ARTIFACT_UNUSED_EXEMPT`（warn × 1）：T03 最终集成交付物 `not_consumed` 豁免

### 需督导关注的两点

1. **ARCH pin 对齐**：账本 seq 445（`02:11:58`）已注册 `ARCH-0001` rev41（`faddc8a8ceb15d7dd8498230c62e292a7dd53ee1566316e2c11b5dbf5bf910f4`），钉 rev40 会报 `E_ARCH_PIN_HASH`，图纸已按账本现行版钉至 rev41。
2. **待 ARCH 裁定**：[ledger_view.py](file:///F:/codist/src/codist/ledger_view.py) 已满 **400/400 行**（零余量），[ledger_store.py](file:///F:/codist/src/codist/ledger_store.py) 499/499、[ledger_shapes.py](file:///F:/codist/src/codist/ledger_shapes.py) 439/443；草稿暂按规则归在既有 `ledger_view`，建议施工前评估单开 ARCH 修订增补 `ledger_query`（`service`，≤400 行）承接 L3/L4 投影实现。
