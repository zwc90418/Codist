# DRW-0048/T03 · run5：修 r2 的三条 P1（写集已到九条，含 `ledger_store.py`）

图纸已升 **rev12**（`task.activated` 1387 / `drawing.activated` 1388）：`src/codist/ledger_store.py` 进写集（D-09，authority `ledger_store#append`，wiring W-18）。写集现在**九条**。

r2 已判**通过**的不要再动：跨 revision 受理（P1-1）、清单整表校验（P2-4）、简报归属（P2-5）、账本三个负例（P1-2 的前半）。

## [P1-1] `worker.py:238` 显式重派与档四守卫不一致

> 同一图同一任务依次出现合法 `@2/BLOCK_NO_ROUTE` 与 `task.activated`、中间没有合法 `task.unblocked` 时，`supervisor_judge:293` 用激活覆盖阻塞，而 `supervisor_converge:370` 仍按活动阻塞拒派；其余预检满足时 worker 可进入通道探测。
修：`_dispatch_route` 在交 `judge_redispatch` 之外，**同时消费档四守卫的拒派结论**（复用 `active_block_codes` / `guard_dispatch` 的同一判据，不要第二套）；存在活动 `BLOCK_NO_ROUTE`（或任何活动任务级阻塞）时拒绝。补用例覆盖这条完整序列：`@2` 阻塞 → `task.activated`（无 `unblocked`）→ 清单项 → **拒派**、零探测、零进程、零新增事件。

## [P1-2] `ledger_shapes.py:510` 无版本记录只在特定码上校验

> 无版本记录仅在 `code == BLOCK_NO_ROUTE` 时进入码表校验；因此无版本的 `task.blocked` 携带仅限 loop 的 `BLOCK_LEDGER_UNRECOVERABLE` 也能写入，回放却不计入任务阻塞。
修：**所有 task-scope 的 `task.blocked` 都按码表版本校验**（无版本 = `@1` 八码），并保证「写入端接受的」与「回放端计入的」是同一判据。补负例：无版本 + loop-only 码 → 拒 `E_FIELD_OUT_OF_RANGE`、零新增事件。

## [P1-3] `ledger_store.py:317` 封套 kind 与码 scope 不一致

> 写入端只检查 `object.kind` 属于全局闭集，随后只把 payload 交给码表校验；「`@2/BLOCK_NO_ROUTE` payload + `object.kind='system'`」仍可写入。
修：写入前校验**封套 kind 与码 scope 一致**——任务级码（含第九码）必须配任务封套；非任务封套带任务级码一律拒 `E_FIELD_OUT_OF_RANGE`。补负例：非任务封套 + 第九码 → 拒、零新增事件；顺带断言「任务封套 + 第九码」仍可写入（正例不变）。

## 硬规矩

1. 只写九条声明路径（`flow_model.py`、`supervisor_judge.py`、`worker.py`、`ledger_shapes.py`、`supervisor_converge.py`、`ledger_core.py`、`ledger_store.py`、`tests/test_m10_redispatch.py`、`dispatch/M9/redispatch-list.json`）+ 自己 `draft.md`/`run/`。不 Git、不碰其它文件。
2. 三条补的用例都必须断言「零探测、零进程、零新增事件」中适用的部分；既有断言一条不许改弱。
3. 必须全绿：`tests.test_m10_redispatch`（9+）、`tests.test_worker_entry` 27/27、`tests.test_m10_preflight` 28/28、`tests.test_channel_adapter` 11/11、`tests.test_ledger_core` 17/17、`tests.test_event_payload_shapes` 18/18、`tests.test_supervisor_converge` 14/14。
4. 写 `dispatch/DRW-0048/T03/draft.md`（`STATUS: draft`），不写 `report.md`；写完即 idle。

## 证据（落 `run/r5-*.out`）

```bat
<py> -X utf8 -m unittest tests.test_m10_redispatch -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m unittest tests.test_channel_adapter -v
<py> -X utf8 -m unittest tests.test_ledger_core -v
<py> -X utf8 -m unittest tests.test_event_payload_shapes -v
<py> -X utf8 -m unittest tests.test_supervisor_converge -v
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/flow_model.py src/codist/supervisor_judge.py src/codist/worker.py src/codist/ledger_shapes.py src/codist/supervisor_converge.py src/codist/ledger_core.py src/codist/ledger_store.py tests/test_m10_redispatch.py dispatch/M9/redispatch-list.json
```
