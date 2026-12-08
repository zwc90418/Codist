# DRW-0064/T01 rev3 方案 A r4 施工收据

派工 `D-af936a14e16f4b44af7f3c7de308584a`，运行 `630bbaecf2a94c51b1029f4660f23473`。REQ-210 / AC-236。

## 注册门禁

C-01 沿用同任务真实实施前红测原件（`dispatch/DRW-0064/T01/run/C-01-d0f2261c-unittest.out`），退出 `1`。C-02 至 C-08 以本轮最终源码实跑，全部退出 `0`，0 skip / 0 expectedFailure。 [gate-results.json](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/gate-results.json)

| 门禁 | 注册命令 | 预期 / 实际退出码 | 原始输出 | SHA-256 |
|---|---|---|---|---|
| C-01 red | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 1 / 1 | [C-01-unittest.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/C-01-unittest.out) | `af4ed40f8e7000eb6ecfd2cddf5b735b6a50ffcfe875a038089cdb4e91166406` |
| C-02 green | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_writer_stamps_monotonic_time` | 0 / 0 | [C-02-unittest.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/C-02-unittest.out) | `0defc31e45e067ba9edfecca5bf687f7cd9dd6ab7e1181845759c1509ef5cee0` |
| C-03 green | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_historical_inversions_use_prefix_max` | 0 / 0 | [C-03-unittest.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/C-03-unittest.out) | `f1d0764faa5441dbe1067e434001fa82a05cec779fdb6dd205bf4d091d2ffec7` |
| C-04 green | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_single_time_comparison_owner` | 0 / 0 | [C-04-unittest.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/C-04-unittest.out) | `c8abb0c436080fe51e570d7dd7d4fa7fe55d97e9dbf911e7b4ca0eac6b680514` |
| C-05 green | `{python} -m unittest tests.test_ledger_time_view.LedgerTimeView.test_all_recovery_paths_share_visible_prefix` | 0 / 0 | [C-05-unittest.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/C-05-unittest.out) | `20dda27369d91ce44d558e52f2e68eeac10708acd8cf1673e7280335e4413585` |
| C-06 green | `{python} -m unittest tests.test_supervisor_recovery_projection tests.test_supervisor_recovery_boundaries tests.test_supervisor_resume` | 0 / 0 | [C-06-unittest.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/C-06-unittest.out) | `dface375c4765e833f93ee03030514ac4490421ced064bc00f978f6ff3b76c4f` |
| C-07 green | `{python} -m unittest tests.test_ledger_time_view` | 0 / 0 | [C-07-unittest.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/C-07-unittest.out) | `4b8eaefe1e60de01ff58d1523ba7c7ba0824d5ed2ccd885d1fdebc116832d765` |
| C-08 green | `{python} -m unittest tests.test_m10_rituals tests.test_ledger_time_view` | 0 / 0 | [C-08-unittest.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/C-08-unittest.out) | `a22fb2d37cdb94cc8946622828401ed68c52b30bb72b00bbf97253b5b006b310` |

## 补充结构与兼容证据

| 项目 | 退出码 | 原始输出 | SHA-256 |
|---|---:|---|---|
| 23×4 矩阵 + 隐藏事实实施前红测 | 1 | [r4-matrix-red.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/r4-matrix-red.out) | `87e0c65c4f804a5437be863cd075ec8252310f759ea3e33625fec3251287f2ab` |
| 23×4 矩阵 + 隐藏事实 + 重入 + 两登记表绿测 | 0 | [r4-matrix-green.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/r4-matrix-green.out) | `ca5300e9194406b81820b824617bba6accb48fab41249146951c2e00c3ef9e27` |
| 架构检查（`codist.arch check`） | 0 | [arch-check.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/arch-check.out) | `98ad2c601f9ca8b7d55a5e612e2d063668a3a9977de2c83661f5c1df2b0e5a74` |
| 行数 / 行尾 / 单函数基线检查 | 0 | [r4-line-check.out](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/r4-line-check.out) | `2e668add60182bb1043742d1cfdcc30395a3e463ab4aebecf8a4cc7662cbabc0` |
| D-3 四组兼容归因（28 / 2 / 5 / 3+1*） | 0 | [d3-compat-check.json](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/d3-compat-check.json) | `3beb961073e1f9aa4adbfac0b6469900ccdd507c23306c779ec2f81780304557` |
| 1385 个保护对象指纹复核（`diff_count=0`） | 0 | [protected-comparison.json](../../../run/workers/630bbaecf2a94c51b1029f4660f23473/protected-comparison.json) | `700f290810436dcc204d4ac69c86a71ed207020e83d507df56bc75c8e7af59e4` |

> `*` `focused` 组的 1 项额外失败 `test_orphan_with_envelope` 源于派发前提交 `7b47672d` 将 `src/codist/worker_runtime.py:20` `_ROUND_LIMITS_S["code"]` 从 `120` 改为 `3600`；C-06 运行 96 项源于派发前工作树 `tests/test_supervisor_resume.py` 已有 67 项测试。本轮未改动上述文件。

## 本轮施工写集

| 文件 | r3 → r4 行数 | 上限 | 行尾 | 改动 |
|---|---:|---:|---|---|
| [supervisor_wake.py:231-251](../../../src/codist/supervisor_wake.py#L231-L251) | 400 → 400 | 400 | LF | 静默/超时回收写链改用持锁 `gate_view` + `classify_suffix`，隐藏同键或冲突零追加返回 `in_flight`。 |
| [supervisor.py:267-273](../../../src/codist/supervisor.py#L267-L273) · [supervisor.py:379-382](../../../src/codist/supervisor.py#L379-L382) | 400 → 400 | 400 | LF | `enforce_convergence_gate` 与 `_converge_guard` 经 `classify_suffix` 去重隐藏同键 `task.blocked`。 |
| [supervisor_adhoc.py:208-335](../../../src/codist/supervisor_adhoc.py#L208-L335) | 400 → 399 | 400 | CRLF | `_finish` 同锁 `gate_view` 统一门时与盖章；消除生效后锁外业务读钟；只读收尾锁内 `gate_time`。 |
| [drawing.py:1147-1248](../../../src/codist/drawing.py#L1147-L1248) | 1674 → 1676 | 1676 | CRLF | `close_drawing` 改 `close_at = gate_at`；`record_evidence_waiver` 经 `classify_suffix` 延后隐藏同键重入并单次取门时。 |
| [ledger_store.py:91](../../../src/codist/ledger_store.py#L91) | 417 → 417 | 423 | CRLF | `_approve_waiver` 使用 `event["at"]` 消除生效前锁内二次读钟。 |
| [test_ledger_time_view.py](../../../tests/test_ledger_time_view.py) | 3741 → 4871 | — | LF | 建成 8 族 23×4 真实矩阵与 4 项真实隐藏事实放行测试，同步 `_LEDGER_WRITE_SITES`（55 / 61）。 |

未触碰目录与禁写集：`ledger/**`、`prd/**`、`arch/**`、`drawings/**`、`reviews/**`、`.codist/**`、`.git/**`、`clock.py`、`arch_clock.py`、`arch_cas.py`、`channel_adapter.py`、`process_tree.py` 及其他非授权代码/测试文件均零改动。**没写 Git**，未发起宿主评审。

详细逐格红绿记录见 [修补记录](repair-post-investigation-r4.md)。
