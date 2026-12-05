C8-A r4 已完成。四个时间戳调用已迁入 `clock.py`，三个永久例外按函数体源码 SHA-256 核准。奇偶分支、等价的 `tz=` 改写，以及 `prd.confirm` 恢复直接读钟都触发 `E_ARCH_CLOCK_READ`。8 条限期例外仍在 rev20 放行，rev21 起到期。

已同步棘轮提示文案，历史收据可显示退役码，新图纸仍拒绝引用该码。定向测试 108 项通过，1 项因 Windows 符号链接权限跳过。

`arch check` 仍有原 PRD pin 错误，以及 4 条待 rev21 归层的临时 finding。内存探针确认补上 `clock` 映射后，这 4 条均消失。详见 [report-r4.md](F:/codist/dispatch/C8-A/report-r4.md:1)。