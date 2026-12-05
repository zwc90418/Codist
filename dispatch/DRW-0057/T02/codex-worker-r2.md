T02 r2 已修复。`tests/test_supervisor_queue.py:417` 现在验证：缺 `REQ-002` 时不发 close 包；覆盖补齐后，包中的目标、检查与确认命令都指向本轮验证的 `M17`，唯一缺口是账本尚无 `milestone.closed`。空缺口、写死的缺口、错误目标和错误命令均被断言拒绝。

`tests/test_supervisor_wake.py:527` 为两条派工用例补了离线评审夹具。除替换旧 `missing_projection` 断言外，未改其他既有断言，也未改生产代码。

验证：队列 12 条、M10 runtime 4 条及相邻套件 153 条均通过。`py` 启动器找不到解释器，改用 Python 3.12.9 直跑；`tests.test_closure` 不存在，已跑实际的六个收口套件。

回执：`dispatch/DRW-0057/T02/report-r2.md:1`。只读自评审因启动时访问被拒而未跑，请督导补评。