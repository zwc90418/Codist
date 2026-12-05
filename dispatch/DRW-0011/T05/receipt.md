# DRW-0011 / T05 施工闭环收据

- 图纸：`drawings/DRW-0011.md`（`codist/drawing@6`，revision 1，已注册）
- 范围：REQ-06 / REQ-07 / REQ-09 / REQ-10；AC-10 / AC-11 / AC-12 / AC-14 / AC-15
- 本轮：T03（dispatch 事件对）、T04（note/inbox 5 秒接手）、T05（本收据）
- 工作区：未写 Git、未写真账本、未改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、
  `OWNERS.json`；新增文件只在 `src/codist/**`、`tests/**`、`dispatch/**`。
- 机器环境：Windows，Python 3.12，`$env:PYTHONPATH='F:\codist\src'`；所有时间由参数注入，
  没有 sleep 5 秒、没有取墙钟做判据。

## 1. 命令与 exit code

| # | 命令 | exit |
|---|---|---|
| 1 | `py -m unittest tests.test_dispatch_events tests.test_note_inbox tests.test_flow_model tests.test_flow_ladder tests.test_flow_dependency_gate` | **0**（119 tests OK） |
| 2 | `py -m codist.flow check --dead-ends` | **0**（8 状态 / 0 死路） |
| 3 | `py -m codist.flow check --ladder` | **0**（4 档 / 8 个 blocked 码） |
| 4 | `py -m codist.drawing check --stage full drawings/DRW-0011.md --root F:\codist` | **0**（pass） |
| 5 | `py -m unittest tests.test_flow_integration` | **0**（2 tests OK） |
| 6 | `py -m codist.flow dispatch --once --root tests/fixtures/dispatch-once` | **0**（recorded） |
| 7 | 同上（第二次，幂等） | **0**（duplicate(no-op)，事件仍 2 条） |
| 8 | `py -m codist.flow note post --affects-current --root tests/fixtures/note-inbox` | **0** |
| 9 | `py -m codist.flow note poll --once --root tests/fixtures/note-inbox` | **0**（1 新条目 / 1 唤醒） |
| 10 | 同上（第二次 poll） | **0**（0 新条目） |

`py -m unittest discover -s tests` 的全量结果见第 6 节：本轮验收期有 4 个
`tests.test_code_capability_trace` 失败，原因是新增 CLI 能力不在冻结的
`docs/capability-baseline.json`；该文件在 B3 派工边界（`docs/**`）之外，督导补丁见第 6 节。

## 2. AC-10 / AC-12：机器结论

| AC | 机器判据 | 结果 |
|---|---|---|
| AC-10 | `py -m codist.flow check --dead-ends` | exit 0，“8 个状态，0 死路” |
| AC-12 | `py -m codist.flow check --ladder` | exit 0，“4 档、8 个 blocked 码、依赖门槛一致” |

状态机与四档没有被本轮改动（`flow_model.py` 未改）；`tests.test_flow_model` /
`tests.test_flow_ladder` 的 53 条断言仍在 119 条验收单测里全绿。

## 3. AC-11：人工判据

- 上游 A 停在 `completed`（未评审）时，依赖门返回 `pending`，下游 B 保持 `pending`；
  依赖等待不是失败，账本里没有 `task.blocked`。
- 机器夹具：`py -m unittest tests.test_flow_dependency_gate` → exit 0（5 tests）。
- 纯函数证据：`fm.dependency_gate(("completed",)) == "pending"`，
  `fm.dependency_gate(("accepted",)) == "ready"`；依赖门对任何状态都不返回 `blocked`。
- 该结论在 `tests/test_flow_integration.py` 的集成链里再次复算（`completed` → `pending`）。

## 4. AC-14：人工判据（dispatch）

**步骤**：在夹具根 `tests/fixtures/dispatch-once` 派一次工并让它正常返回，然后直接读
`ledger/current.jsonl`。夹具的 `dispatch.json` 只启动一个离线 `local` 通道的
`{python} -c print(...)`，不是真实 agent。

**夹具账本（sha 与时刻取自本轮实际运行）**

| seq | type | at | dispatch_id |
|---|---|---|---|
| 1 | `dispatch.requested` | `2026-11-05T04:21:07.355Z` | `D-FIXTURE-0001` |
| 2 | `dispatch.ended` | `2026-11-05T04:21:07.371Z` | `D-FIXTURE-0001` |

- 两条事件 `payload.dispatch_id` 与 `object.id` 都是 `D-FIXTURE-0001`；第二次执行
  `--once` 返回 `duplicate(no-op)`，账本仍是 2 条。
- `requested.payload`：`kind=worker`、`target=T03`、
  `runner={channel:local,vendor:offline,model:fixture-worker}`、`timeout_s=120`、
  `prompt={path:"prompt.md",sha256:"d0c2df84f956b597c6022e7b4877569dd2a7cf9f8ce400ee0e7f400e7a4cbb18"}`、
  `fingerprint=3d8117e3a698403a07f79e57f61abdb50ab6b65c92acb7a6d9bbc580d9cbba55`（覆盖
  command/classify，供幂等比较）。
- `ended.payload`：`outcome=returned`、`exit_code=0`、`error_class=null`、
  `tier=null`、`blocked_code=null`、
  `excerpt={path:"dispatch-runs/D-FIXTURE-0001/excerpt.txt",sha256:"102b8ea8486b819e9887a0dfafd27783fa61b048ee2c31d1380038c9677cbcf1"}`。
- **耗时由 `at` 派生**：`dispatch.pair_duration(evs[0], evs[1]) == 0.016` 秒；直接检索两条
  事件的 JSON，没有任何 `duration` 键（`DURATION_KEYS []`）。命令：

```
py -c "import json; from pathlib import Path; from codist.dispatch import pair_duration; evs=[json.loads(l) for l in Path('tests/fixtures/dispatch-once/ledger/current.jsonl').read_text(encoding='utf-8').splitlines()]; print(pair_duration(evs[0], evs[1]))"
# 0.016
```

**失败四档**（`tests.test_dispatch_events.DispatchFailureTest`，机器断言）

| 失败 | tier | blocked_code |
|---|---|---|
| timeout | 1 | null |
| crash | 2 | null |
| provider_overload | 3 | null |
| auth | 4 | `BLOCK_AUTH_REQUIRED`（在 `flow_model.BLOCKED_CODES` 内） |

档 1–3 只记录、不停；档 4 只把码写进 `dispatch.ended`，`task.blocked` 仍由督导自己写。
CLI 用 exit 1 表示派工失败（事件已记录），exit 2 表示规格/幂等冲突（不写事件）。

## 5. AC-15：人工判据（note）

**步骤 1（真实 CLI，精确按图纸 EP-04/EP-05）**

```
py -m codist.flow note post --affects-current --root tests/fixtures/note-inbox
# note N-20261105T042114207Z-e3008e: posted at 2026-11-05T04:21:14.207Z affects_current=true  (exit 0)
py -m codist.flow note poll --once --root tests/fixtures/note-inbox
# note poll: 1 新条目，1 条唤醒，跳过 0  (exit 0)
```

再执行一次 poll：`0 新条目`（水位按 `mtime/size` 持久化，不重复上报）。note 文件是稳定的
JSON（`schema/note_id/at/kind/affects_current/text` 六字段），发布用临时文件 + `os.link`
（目标不存在才成功，不会覆盖并发写者的同 id note）；`.tmp-*` 被 poll 忽略。

**步骤 2（假时钟证明 5 秒接手，不 sleep）**

```
py -c "..."   # 见下方输出
WORKER_STEPS ['step-1', 'step-2']
PENDING_BEFORE_HANDOFF []
POLL_WAKE ['N-CLOCK-1', 'N-CLOCK-2']
HANDOFF_5S N-CLOCK-1 5.0 True
HANDOFF_5.001S N-CLOCK-2 5.001 False
```

- note 发布于 `2026-11-05T04:00:00.000Z`；`handoff(..., "04:00:05.000Z")` 派生延迟 5.0 秒，
  `within_5s=True`；`04:00:05.001Z` 派生 5.001 秒，`within_5s=False`。
- `WORKER_STEPS` 在发布 note 后仍包含 `step-2`；`post()` 没有等待接手，也没有把 note 放进
  “本轮处理”队列（`PENDING_BEFORE_HANDOFF []`，只有督导 poll 后才进 wake）。
- `affects_current=false` 的 note 会被读到（审计），但不进 wake、不排队；
  `tests.test_note_inbox.NotePollTest.test_affects_current_false_does_not_wake_or_queue` 锁死。
- 接手记录：claim 文件（`inbox.handoff.claims/<id>.claim`）是持久的接手事实，
  `inbox.handoff.jsonl` 是 best-effort 审计副本；claim 的 `O_CREAT|O_EXCL` 保证一条 note
  只被一个督导接手，日志写失败不会丢 note。

## 6. T05 集成链与全量测试

- C-01：`py -m unittest tests.test_flow_integration` → exit 0。链子覆盖
  状态机无死路 → 依赖门 pending → 档 4 产生 `BLOCK_AUTH_REQUIRED` → 一次失败派工落
  一对事件且 tier=4 → worker 写 note 后继续 step-2 → 假时钟 5 秒接手。
- C-02..C-06：见第 1 节第 2、3、6、8、9 行，全部 exit 0。
- **全量** `py -m unittest discover -s tests`：见 `dispatch/M3/B3/fullsuite.final.log`。
  当前 **1697 tests，4 failures**，全部是 `tests.test_code_capability_trace` 的 REQ-63
  能力棘轮：本轮新增 12 个 CLI 能力（`cli:codist.flow#dispatch`、`#note`、`#post`、`#poll`
  与 8 个新开关）不在冻结的 `docs/capability-baseline.json`。该基线在 B3 边界外，督导补丁
  （12 条 `claimed_by` + 新 digest + `ratchet.total=231`）写在 `dispatch/M3/B3/report.md` §5。

## 7. 收据边界

- 本收据只证明“施工链能离线跑通、事件成对、耗时派生、note 5 秒接手”，**不**证明真实
  agent 通道（dsh/codex/claude）可用；fixture runner 是离线 `local` 通道。
- AC-11 / AC-14 / AC-15 是人工判据：上文的命令、账本行、假时钟输出是判据；没有把它们
  记成机器通过。
