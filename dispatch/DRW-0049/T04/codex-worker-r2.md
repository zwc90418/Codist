**T04 申请 repair，未达到交付条件。** 追加和回读直接调用 `arch_headroom` 都会引入 `io → service` 越层依赖和导入环。两条只读探针均复现 `E_ARCH_LAYER_IMPORT`，ARCH 检查退出 2。未开放 `arch.module.provisional`，避免坏事件通过。

已补齐三项反例断言。六条验收命令中五条通过；provisional 套件仍因事件未登记而未通过。实际账本未改，未写 Git、未跑评审、未开 Goal。

**请裁定：**允许将纯校验下沉到 `ledger_core`，供两处必经面共用，并解禁 `arch_headroom.py`，仅用于保留原公开接口并转调领域规则。回执见 `dispatch/DRW-0049/T04/report-r2.md:1`。