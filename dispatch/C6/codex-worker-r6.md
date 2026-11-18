**C6-r6：`STATUS: done`。** 修复了 `del` 抹掉中途可见绑定、dunder 成员漏判包边、裸装饰器未标记为 opaque 三处问题。`arch_layers.py` 恰好 400 行。

指定 72 项测试全部通过。真仓 `arch check` 退出 `0`，阻塞 `0`、stale `0`；49 条基线逐条相等。两份 ARCH 逐字节相同，允许清单和棘轮未改。

[收据](F:/codist/dispatch/C6/report-r6.md:1)记录了各格退出码；[回归证据](F:/codist/dispatch/C6/run/03-negatives.out:48)保留原 47 行，追加 16 格。