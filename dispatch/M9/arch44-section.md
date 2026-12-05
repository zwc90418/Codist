> 触发：`DRW-0026/T02`（`REQ-169` 的 L4 收口清债台账）在「先腾再增」实测后仍撞 400 行硬上限——完整 L4 原型让
> `src/codist/ledger_query.py` 从 392 增到 542 行（L3 310 + L4 228），而 `ledger_view.py` 只剩 7 行余量、
> `ledger.py` 是 `cli` 层不能承接投影计算（`service → cli` 是禁止边）。worker 按合同停手并 `PROPOSE: repair`，
> 这一版就是那次 repair 的前件：先把 L4 的名字登记下来。

> 变更范围：**只动四处** —— ① `revision` **43 → 44**、`title` 跟版；② `modules` 追加 `ledger_close`
> （`component=ledger`、`layer=service`、`status=planned`）；③ M9 的 `target_state` 行模块清单 +1、
> 「16 个规划模块」改「17 个规划模块」；④ `confirmation` 按真实墙钟由 `supervisor` 凭
> `operator@2026-11-25:unattended-M9#ARCH44` 代签，并追加本节。

> 职责边界：`ledger_close` 只承接 **L4**——`stage=close` 的阶段推导、七类受管债务（P2 评审债、带期 P3、
> ARCH 双锚到期、`REVIEW-DEBT`、`RUN-DEBT`、教学债）与未恢复 `deferred` 的聚合、结构化清债清单的确定性渲染；
> **不加载归档正文**、不写任何第二套状态。`ledger_query` 回到只做 L3（四项过滤 + 紧凑摘要 + 归档收据路径）。

> **不动的部分**：`prd` pin 仍 **rev40**；`components`、`layers` 与层间依赖边、`adrs`、`technology`、`build_buy`、
> `current_state`、`gaps`、`migrations`、既有 **154 个模块**（含 8 个尚未转正的 supervisor 子模块）的状态位
> **一字未改，零删除** —— 不命中四条 ARCH 禁区。

> 影响面：`ledger_close` 暂无落盘文件，`arch check` 不会因本版转红；`DRW-0026` 需要 rev2 amend 声明该模块并把
> T02 的 L4 交付从 `ledger_query` 挪过来，然后才重开 T02 的 repair 轮。
