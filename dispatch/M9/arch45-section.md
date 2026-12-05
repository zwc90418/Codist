> 触发：`DRW-0026/T02`（L4 收口清债台账）在 ARCH rev44 新增的 `ledger_close` 上落盘
> `src/codist/ledger_close.py`（≤400 行）与 `tests/test_ledger_query.py` 的 L4 用例；ARCH rev44 仍把它记为 `planned`，
> `arch check` 因此报 `W_ARCH_PLANNED_MATERIALIZED`、`09-closure` 以 `E_ARCH_MODULE_UNMAPPED` 拦下。
> 按「施工期告警、转正前禁止 register 与收口」的口径，本版转正。

> 变更范围：**只动四处** —— ① `revision` **44 → 45**、`title` 跟版；② 模块 `ledger_close`
> `status` `planned → existing`；③ `confirmation` 按真实墙钟由 `supervisor` 凭
> `operator@2026-11-25:unattended-M9#ARCH45` 代签；④ 追加本节变更说明。

> **不动的部分**：`prd` pin 仍 **rev40**；`components`、`layers`、层间边、`adrs`、`technology`、`build_buy`、
> `current_state`、`gaps`、`migrations`、`target_state` 与其余所有模块（除 `ledger_close` 外）
> **一字未改，零删除** —— 不命中四条 ARCH 禁区。

> 边界复核：`ledger_close` 只做 L4（`stage=close` 推导、七类受管债务与未恢复 `deferred` 的聚合、清债清单渲染），
> 不加载归档正文、不写第二套状态、不反向依赖 `cli`；L3 仍在 `ledger_query`（392 行），`ledger_view` 只做 `--tier` 转发。
