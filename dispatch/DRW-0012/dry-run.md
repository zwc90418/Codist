# DRW-0012 rev1 干跑记录

- 候选：`dispatch/M3/B1b/DRW-0012.candidate.md`
- 稿别：`rev1`；`drawing_hash` 前缀 `db3f36fd`（全量 `db3f36fd819e438da8aca9ddc9ccc49e74a37a0b685703de2bb86dab424d3f4b`）
- 依据：PRD-0001 rev17；ARCH-0001 rev3；`codist/drawing@6`
- 结论：候选 `check --stage list` pass，`audit` 0；`--stage full` 仅剩 `E_CONFIRMATION_MISSING`（签名留给督导）

## 缺口

1. scope 覆盖是否只落在 REQ-34/35/36/38/40 与 AC-44/50/51/52/53/56，且每条 scope 条目都有任务 traces 覆盖。
2. `@6` 的 PRD/ARCH pin、模块/层与 ARCH rev3 是否一致，`confirmation` 是否确实未写。
3. 已受理/已派发任务的冻结差集是否在写 rev n+1 之前发生，拒绝时是否三处都不写。
4. `scope` 缩减的 `removed_refs[]` 四段是否可表达，旧任务是否还能认领已移出条目。
5. 跨图依赖 `DRW-xxxx/Txx` 的未知图/未知任务拒绝、全局环与排序是否都有机器入口。
6. `amend --reason repair` 与 `--reason scope` 的边界是否分开，`--of` 是否绑定上一版，失败是否不落盘。
7. skip/resume 的 superseded/deferred 语义、授权留痕、自动改指与 skipped 依赖拒绝是否都有判据。
8. 五个入口的 e2e 是否与 invoke 同签名，wiring 正/负例与集成任务是否覆盖全部入口。

## 处置

| 缺口 | 处置 |
|---|---|
| 1 | scope 五条 REQ、六条 AC 全部有任务 traces 覆盖；T06 收据再逐条复核。 |
| 2 | PRD 钉 rev17，ARCH pin 钉 ARCH-0001 rev3；模块/层均来自 ARCH rev3；`confirmation` 留给督导。 |
| 3 | T01 在 full 提交前比较上一版可信块与台账冻结集合；拒绝路径由 `NoArtifactOnRejectTest` 断言无 artifact/registry/事件。 |
| 4 | T02 在顶层新增可选 `scope_change{removed_refs[]}`，每项强制 ref/to/approved_by/at；`scope` 仍只含 req_refs/ac_refs；范围记录写入 `drawing.validated.payload.scope_change`，旧任务继续引用即拒。 |
| 5 | T03 解析 Txx 与 DRW-xxxx/Txx，查已注册图与目标任务，未知即 `E_DEPEND_UNKNOWN_DRAWING`；全局环与按依赖排序由 `DependencyOrderTest` 锁定。 |
| 6 | T04 的 amend 把 repair 与 scope 分流；`--of` 的 n-1/n/n+1 三种拒绝由 `CommitAtomicityTest` 锁定；差集门在提交前跑，事件/产物/REGISTRY 三点故障注入均不留下半写产物。 |
| 7 | T05 用 `task.skipped{kind,superseded_by,capability_ref,reason,at}` 与 `task.resumed` 的 fold 锁定 superseded 不可复活、deferred 回 pending、自动改指与 `E_DEPEND_SKIPPED`；`ledger_core` 同步事件闭集。 |
| 8 | 五个入口 e2e 与 invoke 逐字同签名；21 条 wiring 都有 e2e 和 negative；T06 的 C-02..C-06 覆盖全部入口。 |

## 复核命令

```powershell
$env:PYTHONPATH="<仓库根>\src"
py -m codist.drawing check --stage list dispatch/M3/B1b/DRW-0012.candidate.md --root <仓库根>
py -m codist.drawing audit dispatch/M3/B1b/DRW-0012.candidate.md --root <仓库根> --json
```

## rev2 干跑

- 稿别：`rev2`（`codist/drawing@7`）；`drawing_hash` 前缀 `a33906cb`
- 执行环境：整仓镜像到 `%TEMP%\d12-dry` 后按 `cwd=<副本根>` 真跑；真仓库的 `tests/` 一个字节未改，`--stage full` 未在真仓库跑过
- 复位口径：每条命令前把 `tests/fixtures/{amend-cycle,scope-change,close-cycle}` 与 `dispatch/M3/B1b` 从真仓库镜像回复本；`T06/C-05` 例外——它必须跑在 `T06/C-04` 的 close 之后，才复现验收顺序
- 点数：19/19 步实跑（exit 与 `run.expect_exit` 逐条相等）；23/23 条 wiring 负例实跑（exit 与 `negative.expect_exit` 逐条相等，声明的 `error_code` 全部在实跑输出里出现或在直证里打印）

### 逐任务逐步骤

| 步 | 任务/运行 | 命令 | 期望 exit | 实测 exit | 输出摘要 |
|---|---|---|---|---|---|
| 1 | T01/C-01 | `{python} -m unittest tests.test_task_freeze` | 0 | 0 | .......................... |
| 2 | T01/C-02 | `{python} -m unittest tests.test_task_freeze.NoArtifactOnRejectTest` | 0 | 0 | . |
| 3 | T01/C-03 | `{python} -m unittest tests.test_drawing_codes_have_fix` | 0 | 0 | ............ |
| 4 | T02/C-01 | `{python} -m unittest tests.test_scope_change_log` | 0 | 0 | ................ |
| 5 | T02/C-02 | `{python} -m unittest tests.test_scope_change_log.ScopeRecordTest` | 0 | 0 | . |
| 6 | T03/C-01 | `{python} -m unittest tests.test_multi_drawing` | 0 | 0 | ........... |
| 7 | T03/C-02 | `{python} -m unittest tests.test_multi_drawing.DependencyOrderTest` | 0 | 0 | ... |
| 8 | T04/C-01 | `{python} -m unittest tests.test_drawing_amend` | 0 | 0 | pass |
| 9 | T04/C-02 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle` | 0 | 0 | pass |
| 10 | T04/C-03 | `{python} -m unittest tests.test_drawing_amend.AmendRepairTest.test_wrong_of_is_refused tests.test_drawing_amend.CommitAtomicityTest` | 0 | 0 | ...... |
| 11 | T05/C-01 | `{python} -m unittest tests.test_skip_resume` | 0 | 0 | ............................... |
| 12 | T05/C-02 | `{python} -m unittest tests.test_skip_resume.ResumeOrderTest` | 0 | 0 | .. |
| 13 | T05/C-03 | `{python} -m unittest tests.test_skip_resume.SkipLedgerShapeTest` | 0 | 0 | ........ |
| 14 | T06/C-01 | `{python} -m unittest tests.test_change_dependency_e2e` | 0 | 0 | ....... |
| 15 | T06/C-02 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle` | 0 | 0 | pass |
| 16 | T06/C-03 | `{python} -m codist.drawing check --stage list dispatch/M3/B1b/DRW-0012.candidate.md --root .` | 0 | 0 | pass |
| 17 | T06/C-04 | `{python} -m codist.drawing close tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --capability-ref e2e --root tests/fixtures/close-cycle` | 0 | 0 | drawing.closed DRW-9001 rev1 seq=6 |
| 18 | T06/C-05 | `{python} -m codist.drawing reopen tests/fixtures/close-cycle/drawings/DRW-9001.md --reason e2e --approved-by operator --capability-ref e2e --scope T01 --root tests/fixtures/close-cycle` | 0 | 0 | drawing.reopened DRW-9001 rev1 seq=7 |
| 19 | T06/C-06 | `{python} -m codist.drawing amend tests/fixtures/scope-change/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change` | 0 | 0 | pass |

逐条完整输出在 `dispatch/A1-DRW-0012/run/dryrun/NN-<任务>-<运行>.out`，机器可读汇总在同目录 `summary.json`。

### 接线负例与 e2e

| 边 | 命令 | 期望 exit | 实测 exit | 声明码 | 实跑首行码 |
|---|---|---|---|---|---|
| W-01 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/drawings/DRW-9002.md --reason repair --of 9 --root tests/fixtures/amend-cycle` | 2 | 2 | `E_REVISION_NOT_MONOTONIC` | E_REVISION_NOT_MONOTONIC |
| W-02 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-scope/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-scope` | 2 | 2 | `E_SCOPE_FROZEN` | E_SCOPE_FROZEN |
| W-03 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-accepted/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-accepted` | 2 | 2 | `E_REVISION_DROPS_ACCEPTED` | E_REVISION_DROPS_ACCEPTED,E_ENTRY_UNREACHABLE,E_DEPENDS_UNKNOWN,E_DEPEND_SKIPPED,E_WIRING_DANGLING,E_DELIVERABLE_INDEX,E_CREATED_COVERAGE,E_ENTRY_CREATOR_UNKNOWN,E_ARTIFACT_UNPRODUCED |
| W-04 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/drawings/DRW-9002.md --reason repair --of 9 --root tests/fixtures/amend-cycle` | 2 | 2 | `E_REVISION_NOT_MONOTONIC` | E_REVISION_NOT_MONOTONIC |
| W-05 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-missing-refs/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-missing-refs` | 2 | 2 | `E_SCOPE_FROZEN` | E_SCOPE_FROZEN |
| W-06 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-dependency/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-dependency` | 2 | 2 | `E_ID_FORMAT` | E_ID_FORMAT |
| W-07 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-unknown-drawing/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-unknown-drawing` | 2 | 2 | `E_DEPEND_UNKNOWN_DRAWING` | E_DEPEND_UNKNOWN_DRAWING,E_DEPEND_SKIPPED |
| W-08 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-superseded/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-superseded` | 2 | 2 | `E_DEPEND_SKIPPED` | E_DEPEND_SKIPPED |
| W-09 | `{python} -m codist.drawing amend tests/fixtures/amend-cycle/bad-out-of-scope/drawings/DRW-9002.md --reason repair --of 1 --root tests/fixtures/amend-cycle/bad-out-of-scope` | 2 | 2 | `E_AMEND_OUT_OF_SCOPE` | E_AMEND_OUT_OF_SCOPE,E_TRACE_OUT_OF_SCOPE |
| W-10 | `{python} -m codist.drawing check --stage full tests/fixtures/skip-resume/bad-state/drawings/DRW-9007.md --root tests/fixtures/skip-resume/bad-state` | 2 | 2 | `E_SEGMENT_TAMPERED` | E_SEGMENT_TAMPERED,E_PAYLOAD_SCHEMA |
| W-11 | `{python} -m codist.drawing check --stage full tests/fixtures/scope-change/bad-missing/drawings/DRW-9004.md --root tests/fixtures/scope-change/bad-missing` | 2 | 2 | `E_AMEND_OUT_OF_SCOPE` | E_AMEND_OUT_OF_SCOPE |
| W-12 | `{python} -m codist.drawing check --stage full tests/fixtures/scope-change/bad-no-record/drawings/DRW-9004.md --root tests/fixtures/scope-change/bad-no-record` | 2 | 2 | `E_AMEND_OUT_OF_SCOPE` | E_AMEND_OUT_OF_SCOPE |
| W-13 | `{python} -m codist.drawing check --stage full tests/fixtures/multi-drawing/bad-unknown/drawings/DRW-9005.md --root tests/fixtures/multi-drawing/bad-unknown` | 2 | 2 | `E_DEPEND_UNKNOWN_DRAWING` | E_DEPEND_UNKNOWN_DRAWING,E_DEPEND_SKIPPED |
| W-14 | `{python} -m codist.drawing check --stage full tests/fixtures/multi-drawing/bad-skipped/drawings/DRW-9005.md --root tests/fixtures/multi-drawing/bad-skipped` | 2 | 2 | `E_DEPEND_SKIPPED` | E_DEPEND_SKIPPED |
| W-15 | `{python} -m codist.drawing check --stage full tests/fixtures/skip-resume/bad-fold/drawings/DRW-9007.md --root tests/fixtures/skip-resume/bad-fold` | 2 | 2 | `E_DEPEND_SKIPPED` | E_DEPEND_SKIPPED |
| W-16 | `{python} -m codist.drawing amend tests/fixtures/scope-change/bad-missing/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change/bad-missing` | 2 | 2 | `E_AMEND_OUT_OF_SCOPE` | E_AMEND_OUT_OF_SCOPE,E_SCOPE_FROZEN |
| W-17 | `{python} -m codist.drawing amend tests/fixtures/scope-change/bad-missing/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change/bad-missing` | 2 | 2 | `E_AMEND_OUT_OF_SCOPE` | E_AMEND_OUT_OF_SCOPE,E_SCOPE_FROZEN |
| W-18 | `{python} -m codist.drawing amend tests/fixtures/scope-change/bad-no-record/drawings/DRW-9004.md --reason scope --of 1 --root tests/fixtures/scope-change/bad-no-record` | 2 | 2 | `E_AMEND_OUT_OF_SCOPE` | E_AMEND_OUT_OF_SCOPE,E_SCOPE_FROZEN |
| W-19 | `{python} -m codist.drawing amend tests/fixtures/scope-change/drawings/DRW-9004.md --reason scope --of 9 --root tests/fixtures/scope-change` | 2 | 2 | `E_REVISION_NOT_MONOTONIC` | E_REVISION_NOT_MONOTONIC |
| W-20 | `{python} -m unittest tests.test_skip_resume.SkipLedgerShapeTest.test_missing_capability_ref_is_refused` | 0 | 0 | `E_SEGMENT_TAMPERED` | （unittest 型：码由用例内部断言，直证见 run/negatives/<边>.code.txt） |
| W-21 | `{python} -m unittest tests.test_ledger_schema.LedgerSchemaTest.test_unknown_type_is_refused` | 0 | 0 | `E_LEDGER_SCHEMA` | （unittest 型：码由用例内部断言，直证见 run/negatives/<边>.code.txt） |
| W-22 | `{python} -m unittest tests.test_drawing_close_cli.CloseCliTest.test_close_unregistered_drawing_exits_two_with_code` | 0 | 0 | `E_SCOPE_FROZEN` | （unittest 型：码由用例内部断言，直证见 run/negatives/<边>.code.txt） |
| W-23 | `{python} -m unittest tests.test_drawing_close_cli.ReopenCliTest.test_reopen_requires_closed_state_and_exits_two` | 0 | 0 | `E_SCOPE_FROZEN` | （unittest 型：码由用例内部断言，直证见 run/negatives/<边>.code.txt） |

### 缺口与处置

`G-*` 是**本轮**（rev2）的缺口编号，与上面 rev1 记录的「缺口 1–8」是两套编号：rev1 的 1–8 已在本文件前半段逐条处置，本轮只新增下面 8 条。

| 编号 | 缺口（实测） | 处置 |
|---|---|---|
| G-1 | `T06/C-04`+`C-05` 复用持久夹具：夹具已带 2 次 `drawing.reopened`，第 2 轮连续验收时 reopen 退 2（`E_SCOPE_FROZEN` 重开次数超过预算），实测见 `run/dryrun/second-acceptance.out` | 改判为**单次入口 e2e**：C-04/C-05 的 `expect` 写明「验收前用版本库字节复位夹具」，可重复的等价证据指到 `T06/C-01` 里把夹具复制到临时根再真跑 CLI 的 `EntryE2ETest` 收口/重开两条用例；复位后两轮实跑均 0（见上表 17/18 行） |
| G-2 | `W-10` 原负例 `check --stage bogus` 实测退 **3**、且不打印任何 `E_*` 码（argparse 用法错误），绑不到已登记拒绝码 | 换成坏账本段的 check 负例：`check --stage full .../skip-resume/bad-state/...` 实测退 2、首行码 `E_SEGMENT_TAMPERED`，已绑进 `negative.error_code` |
| G-3 | F-01 的退出码错误复现：`check --stage full` 的三个坏夹具实测退 **2**（rev1 写的是 3） | `W-11`～`W-15` 的 `negative.expect_exit` 全部改成实测值 2，并逐条绑码 |
| G-4 | 真实码 `E_PAYLOAD_SCHEMA`（W-10/W-20 的输出里）与 `E_INPUT`（check 读不到文件时）都不在 `code_registry.KNOWN_REJECT_CODES` | 不伪造：`W-10`/`W-20` 绑已登记的 `E_SEGMENT_TAMPERED`（同一拒绝的外层码），未登记的真码写在 `negative_case` 与本记录，并在 `receipt.md` 单列 |
| G-5 | 两条边各用同一条命令：`W-01`/`W-04`（都是 `--of 9`）与 `W-16`/`W-17`（都是缺 `removed_refs` 的缩减），触发 `W_WIRING_NEGATIVE_REUSED` | 这两组本来就是「入口可达 + 差集门真的读了上一版/算了增删」的同一次拒绝，在 `negative_case` 里按 checker 的「同一条命令」口径写明为什么一条命令证明两条边 |
| G-6 | 给 `EP-03`/`EP-04` 补出边后，引用入口必须写非空 `resolution_by`（否则 `E_ENTRY_REF_CONFLICT`）；链上唯一外部属主是 `drawing#amend` 的 T04 | `EP-03`/`EP-04` 写 `resolution_by: ["T04"]`，实测 `check --stage list` 的 `E_ENTRY_REF_CONFLICT`/`E_RESOLUTION_ORDER` 归零 |
| G-7 | 本 CLI 的 `--bogus` 退 **3** 且无码（与 `flow` 的 `E_USAGE`/退 2 不同），入口边不能用它做负例 | 入口边改行为负例：`EP-01` 用 `--of 9`、`EP-02` 用坏账本段、`EP-05` 用缺 `removed_refs`、`EP-03`/`EP-04` 用收口/重开状态机用例；都在上表实跑过 |
| G-8 | `EP-03`/`EP-04` 的 `ref.revision` 原指 DRW-0004 rev5，而 DRW-0004 已注册 rev6 | 改指已注册的 rev6；逐字核对 rev6 的 `EP-06`/`EP-07` 的符号名与 invoke 未变，两条引用入口的 e2e 与 rev6 的 invoke 逐字相同 |

### 复跑命令

```powershell
robocopy <仓库根> $env:TEMP\d12-dry /MIR
$env:PYTHONPATH="$env:TEMP\d12-dry\src"; $env:PYTHONIOENCODING="utf-8"
Set-Location $env:TEMP\d12-dry
py -m unittest tests.test_drawing_amend.AmendRepairTest.test_wrong_of_is_refused tests.test_drawing_amend.CommitAtomicityTest
```

复跑执行器：`py dispatch/A1-DRW-0012/tools/drain_dryrun.py`（逐条复位夹具、实跑 19 步 + 23 条负例、写 `run/dryrun/summary.json`）。
