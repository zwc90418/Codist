# DRW-0026 草稿：账本四层投影与历史查询（REQ-169 / AC-195）

> 共用规则见 `dispatch/M9/DRAW-M9B/README.md`，**先读它**。本文件只给这张图的专属范围。

## 范围

- 需求：`REQ-169`（原文见 PRD 机器块，逐字读）
- 验收：`AC-195`，三个 case `c1`/`c2`/`c3`（PRD 里已给出精确测试命令，**图里的 `run.cmd` 必须与它们逐字一致**）
- 模块：`ledger_view`（`existing`）、`ledger`、`ledger_store`、`ledger_shapes`；层 `io`/`domain`。**不得新造模块 id**。

## 已知的现状（我先查过，省你时间）

三条 AC 命令指向的测试**都不存在**：

- `tests/test_ledger_query.py::LedgerQuery.test_query_filters_archive_receipt_references`
- `tests/test_ledger_query.py::LedgerQuery.test_close_projection_no_self_waiver`
- `tests/test_ledger_query.py::LedgerQuery.test_view_tiers_3_and_4_and_rebuilds_all_tiers`

所以这是**真有活**的图。但先自己核实 `ledger view`/`ledger query` 子命令现在长什么样（`src/codist/ledger_view.py`、`cli` 路由、`ledger query` 是否存在），
把「已有」与「缺」分开写进 `report.md`——图只画缺的那部分，已经能跑的写成 `prerequisite` 或证据步。

## 建议任务分解（3 个，可微调但不得超 5 个）

| 任务 | kind | 交付 | 证哪个 case |
|---|---|---|---|
| T01 | build | `ledger query --task/--object/--type/--since-seq` 过滤历史，返回紧凑事件摘要 + 归档收据路径，**不加载归档正文**；`ledger view --tier 3` 与 L1/L2 共用同一只读投影 | `AC-195` c1 |
| T02 | build | `ledger view --tier 4` 仅在 `stage=close` 可调，汇总 P2 评审债、带期 P3、ARCH 双锚到期、`REVIEW-DEBT`、`RUN-DEBT`、教学债、未恢复 `deferred`，成结构化清债清单；**M8 派发路径不注入 L4**；仅生成清单或仅有督导建议时未修复 P2 仍阻塞收口 | `AC-195` c2 |
| T03 | integration | 四层在各自夹具里删缓存后重算，输出**逐字节一致**；`--tier 3`/`--tier 4` 在 close 夹具中都可调 | `AC-195` c3 |

## 必须写进 `must_not` 的边界（照 REQ-169 原文）

1. L3 不得默认加载或整扫归档正文（只给路径 + 摘要）。
2. L4 不得在非 `stage=close` 时加载；M8 派发不注入。
3. 四层都只能由**事件 + 受管债务表**派生；不许落盘第二套真相、不许手改 JSON/JSONL。
4. 缓存可删、可重建，重建结果必须逐字节相同（确定性排序、可注入时钟）。

## 行数预算提醒

`ledger_view.py` 等既有文件可能已接近 400 行。若确实放不下：**优先在既有模块内等量替换/迁移**，
实在需要新文件就在 `report.md` 的「待 ARCH 裁定」里列出（新模块登记要督导单开 ARCH 修订），
图里先用最接近的既有模块并把交付写在该模块的路径下。**不许用让 `enumerate_inventory`（AST）看不见的折叠语法绕行数。**

## 产物

`drawings/DRW-0026.md` + `dispatch/M9/DRAW-M9B/report-DRW-0026.md`（格式见 README §7）。
