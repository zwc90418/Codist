C4-r11 已完成。`from . import leaf` 缺少模块文件时，`arch check` 现在退出 `2`，在导入行报 `E_ARCH_CLOCK_READ`：「静态导入无法解析」。

三格实测全部通过：有时钟调用时定位 `leaf.py:2`；删除文件后定位 `probe_pkg/__init__.py:1`；显式 `from .leaf import check` 有文件时退出 `0`，缺文件时仍退出 `2` 并定位 `leaf.py`。

32 个定向模块、321 项测试全部通过。真仓检查退出 `0`，0 阻塞、20 条既有告警；闭包仍为 71 个模块，11 次命中与 11 条登记逐位置相等。候选和允许清单字节未变，仓内未发现包内符号导入。

详见 [验收报告](F:/codist/dispatch/C4/report-r11.md:1)和[收据](F:/codist/dispatch/C4/receipt.md:1)。未注册、签字或重建。