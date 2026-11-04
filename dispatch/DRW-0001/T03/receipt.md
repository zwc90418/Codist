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

## rev26/rev27 复跑（2026-11-04，`fix-round-2026-11-05a`）

> 本节是 rev26 新增交付物 `T03/D-05` 的收据：`DRW-0001` rev26（seq 145）与 rev27（seq 147）注册后，按 rev27 的 `traces` 复跑集成面的 AC 命令。旧的两节（rev24 复跑）保留为历史。

| 步骤 | 命令 | 结果 |
|---|---|---|
| C-24 | `{python} -m codist.ledger rotate --force`（closure 隔离副本；另在本机临时副本实测两次） | 首次 exit 0、第二次 exit 0（`current` 为空 → 幂等空操作）；副本 `verify --full` exit 0 |
| C-25 | `{python} -m codist.ledger verify --full` | exit 0 |
| C-26 | `{python} -m codist.ledger recover` | exit 0（HEAD 与链一致；只重建，不写事件） |
| C-27 | `{python} -m codist.dsh_bridge new --title t --prompt-file tests/fixtures/dsh/prompt.txt --workspace W --credentials tests/fixtures/dsh/credentials.yaml --base 127.0.0.1:9` | exit 2、stderr 首行 `E_DSH_UNREACHABLE`（离线，不建会话、不碰真实 DSH） |
| C-28 | `{python} -m codist.milestones propose --prd prd/PRD-0001.md` | exit 0；跑前跑后 `git status` 无新增/改写（不写 `docs/plan.milestones.json`） |
| C-29 | `{python} -m unittest tests.test_ledger_read` | 7 tests OK |
| C-09 | `{python} -m unittest tests.test_dsh_bridge` | 28 tests OK |
| C-10 | `{python} -m unittest tests.test_cli_exit` | 6 tests OK（含最小根 clean-copy 子用例；rev27 补 4 条逐字 AC 步骤后转绿） |
| C-19 | `{python} -m unittest tests.test_ledger_capability_denied` | 4 tests OK |
| C-20 | `{python} -m unittest tests.test_milestones_propose_prd` | 4 tests OK |

说明：`rotate --force` 与 `plan --write` 由 `codist.closure` 的 `_needs_isolation` 在仓库副本上执行；本表只记录可复核的退出码，不替代 `closure check` 的 L1 复跑。
