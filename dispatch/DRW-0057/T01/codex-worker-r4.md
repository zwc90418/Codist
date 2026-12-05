只新增一条回归用例 `tests/test_m10_rituals.py:294`，未改生产实现。它验证启动恢复遇到 `EIO` 时只取锁一次、零退避、原异常实例原样抛出，且账本文件集和字节不变。内存变异验证也确认：若把 `EIO` 误纳入重试，该用例会失败。

- `py -X utf8 -m unittest tests.test_m10_rituals`：11 条全绿，退出码 `0`。
- `py -X utf8 -m codist.arch check arch/ARCH-0001.md`：退出码 `0`，仅有预算未校准警告。

断言行号和行数对照已写入 `dispatch/DRW-0057/T01/report-r4.md:1`。