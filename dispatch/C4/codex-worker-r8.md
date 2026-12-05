**C4-r8：`STATUS: done`。** 只修了两处测试夹具：`tests/test_arch_v4_gates.py:212` 在移除时钟调用后清空允许清单；`tests/test_arch_impact_diff.py:54` 保留其余共享模块，只移除 `review_placeholder`，并保留 `core_rule` 改归属的场景。断言和期望值均未改动。

三个指定模块的 32 项测试、原 32 模块套件的 315 项测试全部通过，两次退出码均为 `0`。已更新 `dispatch/C4/run/04-target-tests.out:1`，并在 `dispatch/C4/report-r8.md:3` 记录修复前后的断言行。未运行全量套件，未写 Git。