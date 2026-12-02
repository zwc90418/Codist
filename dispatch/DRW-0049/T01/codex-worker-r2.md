T01 第二轮修补完成。`current=979、limit=400` 时，默认上限为 **1179**，单次授权上限为 **1379**；默认放行 `to=984`，拒绝无授权的 `to=1180`。`GOOD` 仅新增指定的 `ratchet.allocated` 正例。

四组测试共 **84 项全绿**，其中形状测试 **18/18**。四个生产文件均未超行数上限。`arch check` 仅有 `ledger_core.py` 和 `ledger_shapes.py` 的 `E_ARCH_RATCHET_GROWTH` 阻断，另有两条非阻断告警。五条命令的原始输出和退出码已原样贴入 `dispatch/DRW-0049/T01/report-r2.md:22`。

未写账本、未改 `arch/`、未跑评审、未开宿主 Goal。rev2 已注册，但 `drawings/DRW-0049.md:30` 正本仍是 rev1；请在启动督导前同步 rev2 正文。