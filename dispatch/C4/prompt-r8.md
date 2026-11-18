# C4-r8：只修两处测试夹具（r7 的定向验收阻塞）

`dispatch/C4/report-r7.md` 标 `STATUS: blocked`，原因只有两条**测试夹具**跟不上新契约：

1. `tests/test_arch_v4_gates.py:212`：`injected-today` 用例把源码改成 `def check(context): return context['today']`
   （不再有时钟调用），但仍保留了该 path/line 的允许清单条目。新的双向计数把这条**未消费登记**
   判为 `E_ARCH_CLOCK_READ@/clock-allowlist/0`（这是正确行为）。修法：该用例在“无调用”形态下
   把允许清单写成 `[]`；要保留“过期登记被拒”的用例就另起一格（合法命中 + due 过期）。
2. `tests/test_arch_impact_diff.py:58`：`support.arch_block()` 现在的模块集合比这条用例写作时多
   （r5 给夹具补了时钟模块），而该用例把 head 的 `modules` 整体换成一个，导致 `removed` 多出 8 个。
   修法：head 从 `support.arch_block()` 出发，只删/改它要验的那一个（`review_placeholder`），
   其余模块保留；断言 `removed == ["review_placeholder"]` 不变。

## 授权与要求

- 只改这两个测试文件；**不许改断言集合、不许改期望值去迁就实现**（除上面第 1 条的允许清单夹具形态）。
- 改完跑：
  `python -m unittest tests.test_arch_impact_diff tests.test_arch_v4_gates tests.test_arch_clock_closure`
  以及 `dispatch/C4/run/04-target-tests.out` 里的同一套 32 个模块，全部 OK；
  覆盖 `dispatch/C4/run/04-target-tests.out`（首行命令 + 末行 `[exit N]`）。
- 写 `dispatch/C4/report-r8.md`：`STATUS: done|blocked`、退出码、两处改动的 `file:line`、
  以及“断言未被放宽”的一句说明（列出改动前后同一断言行）。
- 不碰 `src/`、`arch/`、`ledger/`、`drawings/`、`reviews/`、`prd/`；不许 Git 写；不许跑全量套件；
  不许注册/重建；不许起 codex。
