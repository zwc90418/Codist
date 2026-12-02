DRW-0049 / T04 rev15 已完成，回执见 `dispatch/DRW-0049/T04/report-r5.md:1`（`STATUS: done`）。

- 追加与跨段回读共用领域投影：同一模块第二次映射（包括同层）一律报 `E_LEDGER_SCHEMA`；重放 rev53 不会让 rev56 降版，同版本不同 payload 也会被拒。
- `headroom` 分开报告已获余额与默认可申请额度。实仓 `ledger_core.py` 为 1104 行，生效分配上限为 1170，独立复算得到 `remaining: 66`、`default_remaining: 200`。158 个文件耗时 0.314 秒。
- 指定九条证据命令全部退出 0，六组共 199 项测试通过。额外 ARCH 注册回归有一项因旧夹具使用非法 `E_SAMPLE` 报错，已记入回执。

未写账本，未运行外部评审或宿主 Goal。