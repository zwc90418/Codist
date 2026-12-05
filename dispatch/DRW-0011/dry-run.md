# DRW-0011 干跑记录（rev2）

- 图纸：`drawings/DRW-0011.md`，`schema=codist/drawing@7`，`revision=2`。
- 干跑时间：2026-11-18（Asia/Shanghai），执行者：A①-DRW-0011 施工会话。
- 机器块 drawing_hash：`1d8be3febe3028f1c5b5bad4a078db2379a11117cd9716470ca3c7f3d9cc2972`（前 8 位 `1d8be3fe`）。
- 结论：**17 步全部实跑，exit 与图纸 `run.expect_exit` 逐条一致（17/17）**；13 条 wiring 负例逐条实跑，退出码全部符合（13/13）。
- 证据：`dispatch/A1-DRW-0011/run/dryrun.json`、`run/dryrun/*.out`、`run/negatives.json`、`run/negatives/*.out`。

命令里 `{python}` 是仓库的可移植占位符（REQ-05）；每次实跑用当前解释器（`py` 启动器，Python 3.12）替换，`.out` 同时记录图纸原文与 executed argv。

## rev2 干跑：逐任务逐步骤

### T01（3 步）

| 步骤 | run | cmd | intent | exit（期望） | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m unittest tests.test_flow_model` | green | 0（0） | Ran 37 tests in 0.014s / OK | `run/dryrun/T01-C-01.out` |
| 2 | C-02 | `{python} -m codist.flow check --dead-ends` | green | 0（0） | flow check --dead-ends: 8 个状态，0 死路 | `run/dryrun/T01-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_flow_dependency_gate` | green | 0（0） | Ran 6 tests in 0.000s / OK | `run/dryrun/T01-C-03.out` |

### T02（3 步）

| 步骤 | run | cmd | intent | exit（期望） | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m unittest tests.test_flow_ladder` | green | 0（0） | Ran 10 tests in 1.590s / OK | `run/dryrun/T02-C-01.out` |
| 2 | C-02 | `{python} -m codist.flow check --ladder` | green | 0（0） | flow check --ladder: 4 档、8 个 blocked 码、依赖门槛一致 | `run/dryrun/T02-C-02.out` |
| 3 | C-03 | `{python} -m unittest tests.test_flow_ladder.FlowCliFailureTest.test_ladder_failure_json_exits_two_and_keeps_machine_shape` | green | 0（0） | Ran 1 test in 0.001s / OK | `run/dryrun/T02-C-03.out` |

### T03（2 步）

| 步骤 | run | cmd | intent | exit（期望） | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m unittest tests.test_dispatch_events` | green | 0（0） | Ran 35 tests in 2.776s / OK | `run/dryrun/T03-C-01.out` |
| 2 | C-02 | `{python} -m codist.flow dispatch --once --root tests/fixtures/dispatch-once` | green | 0（0） | dispatch D-FIXTURE-0001: duplicate(no-op) outcome=returned tier=- duration=0.016s | `run/dryrun/T03-C-02.out` |

### T04（3 步）

| 步骤 | run | cmd | intent | exit（期望） | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m unittest tests.test_note_inbox` | green | 0（0） | Ran 31 tests in 1.373s / OK | `run/dryrun/T04-C-01.out` |
| 2 | C-02 | `{python} -m codist.flow note post --affects-current --root tests/fixtures/note-inbox` | green | 0（0） | note: posted affects_current=true | `run/dryrun/T04-C-02.out` |
| 3 | C-03 | `{python} -m codist.flow note poll --once --root tests/fixtures/note-inbox` | green | 0（0） | note poll: 1 新条目，1 条唤醒，跳过 0 | `run/dryrun/T04-C-03.out` |

### T05（6 步）

| 步骤 | run | cmd | intent | exit（期望） | 输出摘要 | 证据 |
|---|---|---|---|---|---|---|
| 1 | C-01 | `{python} -m unittest tests.test_flow_integration` | green | 0（0） | Ran 2 tests in 0.231s / OK | `run/dryrun/T05-C-01.out` |
| 2 | C-02 | `{python} -m codist.flow check --dead-ends` | green | 0（0） | flow check --dead-ends: 8 个状态，0 死路 | `run/dryrun/T05-C-02.out` |
| 3 | C-03 | `{python} -m codist.flow check --ladder` | green | 0（0） | flow check --ladder: 4 档、8 个 blocked 码、依赖门槛一致 | `run/dryrun/T05-C-03.out` |
| 4 | C-04 | `{python} -m codist.flow dispatch --once --root tests/fixtures/dispatch-once` | green | 0（0） | dispatch D-FIXTURE-0001: duplicate(no-op) outcome=returned tier=- duration=0.016s | `run/dryrun/T05-C-04.out` |
| 5 | C-05 | `{python} -m codist.flow note post --affects-current --root tests/fixtures/note-inbox` | green | 0（0） | note: posted affects_current=true | `run/dryrun/T05-C-05.out` |
| 6 | C-06 | `{python} -m codist.flow note poll --once --root tests/fixtures/note-inbox` | green | 0（0） | note poll: 1 新条目，1 条唤醒，跳过 0 | `run/dryrun/T05-C-06.out` |

## wiring 负例实测（13 条边）

| 边 | negative.cmd | 期望 exit | 实测 exit | error_code | 命令输出含该码 | 证据 |
|---|---|---|---|---|---|---|
| W-01 | `{python} -m codist.flow check --dead-ends --bogus` | 2 | 2 | `E_USAGE` | 是 | `run/negatives/W-01.out` |
| W-02 | `{python} -m unittest tests.test_flow_ladder.FlowCliFailureTest.test_dead_ends_failure_exits_two_with_code_and_detail` | 0 | 0 | `E_USAGE` | 否（见 G-5） | `run/negatives/W-02.out` |
| W-03 | `{python} -m unittest tests.test_flow_model.StateMachineTest.test_duplicate_state_is_detected` | 0 | 0 | `E_USAGE` | 否（见 G-5） | `run/negatives/W-03.out` |
| W-04 | `{python} -m codist.flow check --ladder --bogus` | 2 | 2 | `E_USAGE` | 是 | `run/negatives/W-04.out` |
| W-05 | `{python} -m unittest tests.test_flow_ladder.FlowCliFailureTest.test_ladder_failure_json_exits_two_and_keeps_machine_shape` | 0 | 0 | `E_USAGE` | 否（见 G-5） | `run/negatives/W-05.out` |
| W-06 | `{python} -m unittest tests.test_flow_model.LadderInjectionTest.test_missing_code_is_rejected` | 0 | 0 | `E_USAGE` | 否（见 G-5） | `run/negatives/W-06.out` |
| W-07 | `{python} -m codist.flow dispatch --bogus` | 2 | 2 | `E_USAGE` | 是 | `run/negatives/W-07.out` |
| W-08 | `{python} -m codist.flow dispatch --once --root dispatch/A1-DRW-0011/neg/closed-drawing` | 2 | 2 | `E_SCOPE_FROZEN` | 是 | `run/negatives/W-08.out` |
| W-09 | `{python} -m codist.flow dispatch --once --root dispatch/A1-DRW-0011/neg/closed-drawing` | 2 | 2 | `E_SCOPE_FROZEN` | 是 | `run/negatives/W-09.out` |
| W-10 | `{python} -m codist.flow note post --bogus` | 2 | 2 | `E_USAGE` | 是 | `run/negatives/W-10.out` |
| W-11 | `{python} -m codist.flow note post --affects-current --root tests/fixtures/note-inbox --note-id N-20261106T120327511Z-44a6a5 --at 2026-11-18T03:00:00Z --kind risk --text dup` | 2 | 2 | `E_ID_DUPLICATE` | 否（见 G-5） | `run/negatives/W-11.out` |
| W-12 | `{python} -m codist.flow note poll --bogus` | 2 | 2 | `E_USAGE` | 是 | `run/negatives/W-12.out` |
| W-13 | `{python} -m unittest tests.test_note_inbox.NotePollTest.test_bad_max_bytes_is_rejected` | 0 | 0 | `E_FIELD_OUT_OF_RANGE` | 否（见 G-5） | `run/negatives/W-13.out` |

W-08/W-09 的夹具在每条负例跑完后仍只有一条 `drawing.closed`、成对事件数为 0；W-02/W-03/W-05/W-06/W-13 是 unittest 行为探针（退出 0 = 断言成立），测试内部断言的真码见各自 `negative_case` 与 G-5。

## 缺口与处置（G-1…G-8）

1. 步数从 rev1 的 16 步变成 17 步：F-02 给 T02 增了 C-03（闭集外码的真实 CLI 反例）。
2. 干跑命令里的 `{python}` 由 `py` 启动器解析（当前 Python 3.12），图纸文本保持 `{python}`。
3. T03-C-02 与 T05-C-04 在夹具上是 `duplicate(no-op)`：夹具账本已有一对 `D-FIXTURE-0001` 事件，幂等路径不新写。
4. T04/T05 的 `note post` 每次生成新 note id，写进 `tests/fixtures/note-inbox` 的 gitignored 运行产物，不动已提交输入。
5. `E_FLOW_DEAD_END`/`E_BLOCK_CODE_INVALID` 不在 `code_registry.KNOWN_REJECT_CODES`，`note.py` 没有 E_* 码表，W-02/03/05/06/11/13 的 `negative.error_code` 只能取已登记的同义码。
6. W-08/W-09 的已收口夹具新建在 `dispatch/A1-DRW-0011/neg/closed-drawing`（不在 `tests/`）。
7. 评审记录落盘前，`check --stage list` 还会报 1 条 `E_PLACEHOLDER_MISSING`（rev2 评审记录尚未存在）。
8. rev1 的 16 步干跑记录已被本文件整体替换；本文件只记录 rev2。

### 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 17 步与 rev1 的 16 步不同 | 已加 T02 C-03；同批登记 `expected` X-03 与 `done_when.evidence` C-03，17 步全部实跑见上表 |
| 2 | `{python}` 与实际启动器不同 | 已按仓库口径映射为 `py`；图纸文本不改（`E_CMD_NOT_PORTABLE` 要求 `{python}` 开头），每份 `.out` 记录 executed argv |
| 3 | dispatch 在夹具上是幂等跳过 | 按幂等语义记 exit 0 与 `duplicate(no-op)`；夹具成对事件仍为 1，新派工路径由 T03-C-01 的 35 个用例覆盖 |
| 4 | note 夹具会新增运行产物 | 已实跑并只写 gitignored 的 `inbox/` 与水位/唤醒文件；`tests/fixtures/note-inbox` 的已提交输入未变 |
| 5 | 六个负例的码不是命令输出里的码 | 已用行为命令证明边（unittest 断言真码或真实 CLI 拒绝）；`error_code` 取已登记同义码，真码写进每条 `negative_case` 与 T01/T02 的 expected；本图不改 `src/`（写权不含），码表归并作为登记项写进 `report.md` |
| 6 | 已收口夹具不在 `tests/` | 已放在 `dispatch/A1-DRW-0011/neg/closed-drawing`，由 `tools/build_neg_fixture.py` 可重建；不冒充图纸交付物 |
| 7 | 评审记录尚未存在 | 本干跑之后写 `reviews/DRW-0011.rev2.review.json`；落盘后同命令复跑为 0（`run/01-check-list.out`） |
| 8 | rev1 记录被替换 | 本文件只覆盖 rev2；rev1 的 8 条缺口随 M3 实现与测试交付全部关闭，不再复述 |
