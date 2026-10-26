# T03 收据：rev24 复跑（绑定 `009abd3`）

> 时间：2026-10-26T23:05+08:00。解释器：Python 3.12.9（`{python}`）。
> 代码基线：`009abd389240dd38636f38de9192912a2b679e65`（本图注册前最后一个代码提交）。
> 图纸候选：`dispatch/DRW-0001/rev24/candidate.md` 的 `drawing_hash = feabbf4e7f0fe3b264a080d0a48aced570f1bb48f0fec521e36e6a910eaca0c3`（`confirmation` 之前的块哈希；本收据的 C-07/C-16 复跑在 `009abd3` 上完成，与最终候选的差异仅是合同文本，生产代码与三个测试文件无差异）。
> 本收据只记录复跑事实，不改代码、不改账本真值。

## C-07 / C-16 复跑

| 收据 | 命令 | 结果 |
|---|---|---|
| C-07 | `{python} -m unittest tests.test_ledger_e2e` | 2 tests OK，退出 0 |
| C-16 | `{python} -m unittest tests.test_ledger_e2e tests.test_plan_segments tests.test_cli_exit` | 19 tests OK，退出 0 |

## 说明

- 两组都在本机可写环境跑；`test_ledger_e2e` 只在临时副本里写盘，不碰 `ledger/` 真账本。
- 这是 DEC-25 所指的"rev24 复跑收据"：历史事实（`b786728` 晚于 rev23 注册 71 秒）不回滚，本收据固定被测代码基线，不再用会移动的"当前 HEAD"。
- 复跑只证明"在这份代码基线上收据可重现"；它不替代注册门禁与独立干跑。
