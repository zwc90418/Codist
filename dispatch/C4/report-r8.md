# C4-r8 定向验收

STATUS: done

- `tests/test_arch_v4_gates.py:212`：切换到注入的 `today` 后将时钟允许清单写为 `[]`；此前合法命中的过期登记拒绝断言不变。
- `tests/test_arch_impact_diff.py:54`：保留共享夹具的其余模块，只移除 `review_placeholder`，并保留 `core_rule` 改归属到 `review` 的场景。

断言未被放宽，改动前后原文相同：
- `tests/test_arch_v4_gates.py:212` → `tests/test_arch_v4_gates.py:213`：`self.assertEqual(cli(path, root)[0], 0)`
- `tests/test_arch_impact_diff.py:58` → `tests/test_arch_impact_diff.py:61`：`self.assertEqual(diff["modules"]["removed"], ["review_placeholder"])`

- `python -m unittest tests.test_arch_impact_diff tests.test_arch_v4_gates tests.test_arch_clock_closure`：32 项通过，退出码 `0`。
- 原 32 模块定向套件：315 项通过，退出码 `0`，见 `dispatch/C4/run/04-target-tests.out:1`。
