# C4-r5 交接：ARCH-0001 rev20

STATUS: done

- 真实 `arch check` 退出 0（0 阻塞、20 告警）；`--placeholder` 退出 2，唯一阻塞 `E_PLACEHOLDER_MISSING`。定向套件退出 0：24 个模块、228 项通过。
- `arch_hash`: `52c2ad29ab4b266c33c8744d15c0d5a08657b8c298b4e6c5b741df3871584b57`
- 文件大小：105746 bytes；SHA-256: `c876cae7802f7c3a534740deac390718c5f0b5d3c27b621e50d71e43a5a08a65`
- 16 个组件，107 个模块映射（99 existing、8 planned）；时钟闭包 70 个模块、11 条限期例外。
- 告警：14 条 REQ 未承载、1 条预算未校准、5 条当轮增长获批（`arch_register.py`、`arch_schema.py`、`drawing_arch_pin.py`、`drawing_codes.py`、`milestones.py`）；`ownership.py` 无审批。
- 既有 49 个 ARCH 双入口负例通过；推进门三个负例在里程碑 `confirm` 与图纸 `check` 同码、零新事件、零产物；真实 rev20 standard 和合法 minimal 均通过。

## 记一笔

- G-2/S2/A5：通用 ADR 门未接。G-3/S3/M3：`CheckContext` 注入未做，V5 的 M2 已逾期；rev21 起未撤销的例外会拒。
- M3：三条越层边和两处 domain 读盘仍待收敛；真实源码层比对门未接，`violations` 自报门不替代它。
- M8：`ownership.py` 从 1207 降到 400；rev19 的 898/M2 逾期保留，机器 due 20，rev21 开始拒；不算本轮获批。
- D8 待预算校准；14 条未承载 REQ 保留原 M7 认领计划。事件封套仍用 `@3`，快照内容用 `@4`。
- 督导按新哈希复核，再补真实评审占位或记录与签字。本轮未改候选 `confirmation`、未注册、未重建、未起外部评审、未跑全量套件。

逐项判据见 `dispatch/C4/receipt.md`；复跑入口 `dispatch/C4/run/probe_r5.py`。
