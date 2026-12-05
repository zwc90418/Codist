> 触发：`DRW-0026`（账本四层投影与历史查询，`REQ-169`）的草稿在出图时撞到容量墙：`ledger_view.py` **400/400 行**（零余量，
> 且它的 `--tier 3` 探针已被既有测试钉住）、`ledger_store.py` **499/499**、`ledger_shapes.py` **439/443**。
> `ledger query` 的四项过滤 + 紧凑摘要 + 归档收据路径 + L3/L4 投影无处安放，硬塞只能靠折叠语法或削既有行为。
> 按 rev33/rev41 的先例，出图前先登记名字，投产后再转正。

> 变更范围：**只动四处** —— ① `revision` **41 → 42**、`title` 跟版；② `modules` 追加 `ledger_query`（`component=ledger`、`layer=service`、`status=planned`）；
> ③ M9 的 `target_state` 行模块清单 +1、「15 个规划模块」改「16 个规划模块」；
> ④ `confirmation` 按真实墙钟由 `supervisor` 凭 `operator@2026-11-25:unattended-M9#ARCH42` 代签，并追加本节。

> **不动的部分**：`prd` pin 仍 **rev40**；`components`、`layers` 与层间依赖边、`adrs`、`technology`、`build_buy`、`current_state`、
> `gaps`、`migrations`、既有 **153 个模块**（含 8 个尚未转正的 supervisor 子模块）的状态位**一字未改，零删除** ——
> 不命中四条 ARCH 禁区（不是删/推翻 ADR、不是删层或既有层间边、不是增删 technology）。

> 影响面：`ledger_query` 暂无落盘文件，`arch check` 不会因本版转红；`DRW-0026` 草稿需要重钉 rev42 并把 T01/T02 的交付拆到
> `ledger_query`（`ledger_view` 只保留 `--tier` 投影入口），否则施工时必然撞行数红线。
