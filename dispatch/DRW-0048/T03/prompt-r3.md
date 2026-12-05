# DRW-0048/T03 · run3：按 astra-r1 修 3 个 P1 + 2 个 P2（写集已扩到七个路径）

图纸已升 **rev9**（`task.activated` 1378 / `drawing.activated` 1379）：`ledger_shapes.py` 与 `supervisor_converge.py` 已进 T03 写集（D-06 / D-07），并新增 `supervisor_converge` 模块条目、`ledger_shapes#block_code_table_violations`、`supervisor_converge#active_block_codes` 两个 authority 与 W-14/W-15 接线。**这两个符号名是图纸钉死的，函数名必须逐字一致。**

写集（七个路径）：`src/codist/flow_model.py`、`src/codist/supervisor_judge.py`、`src/codist/worker.py`、`src/codist/ledger_shapes.py`、`src/codist/supervisor_converge.py`、`tests/test_m10_redispatch.py`、`dispatch/M9/redispatch-list.json`。

## [P1-1] `supervisor_judge.py:264` 跨 revision 绕过受理终态

> 裁决先按候选 revision 过滤 `task.accepted`。同一 `(drawing, task)` 在 rev7 已受理、rev8 又激活时，旧受理被丢弃 → rev8 可通过。
修：**受理终态按 `(drawing, task)` 保留、不按 revision 过滤**；只有「激活授权」绑定 revision。补跨版负例：rev7 已 `task.accepted`、rev8 有 `task.activated` + 清单项 → 裁决拒绝、零通道、零子进程、账本零新增。

## [P1-2] `ledger_shapes.py:490` 账本入口不校验「版本 + 码」组合

> 只判版本值已知；其它必填字段合法时，无版本或 `@1` 的第九码能入账；未知版本经 `ledger_core:305` 包装后外层码是 `E_SEGMENT_TAMPERED`。
修：实现 **`block_code_table_violations(value)`**（名字逐字），按显式 `block_code_table` 判「版本 + 码」：`@1` 只许既有八码、`@2` 才许 `BLOCK_NO_ROUTE` 且仅 task scope、缺/未知版本一律拒；**账本写入入口复用同一判定**，拒绝码统一 `E_FIELD_OUT_OF_RANGE`（不许被包装成 `E_SEGMENT_TAMPERED`）。补：三个负例从**账本入口**走（不是只走裁决），断言拒绝码、零新增事件；旧八码记录回放原样。

## [P1-3] `supervisor_converge.py:222` 档四回放不认 `@2`

> 合法写入 `@2/BLOCK_NO_ROUTE` 后，收敛守卫回放仍只认旧 `TASK_BLOCKED_CODES`，不计入 `active_blocks`。
修：实现 **`active_block_codes(events)`**（名字逐字），按每条 `task.blocked` 的显式版本取合法码子集（`@2` 含第九码）；收敛守卫据此拒绝重派；旧八码行为不变。用真实计划产生的事件验证 `guard_dispatch` 会拒绝。

## [P2-4] `worker.py:222` 清单只校验被请求的那一行

修：选目标前先校验**整表**——顶层数组、每行三必含键、按 `(drawing_id, task_id)` 唯一、按图号任务号排序；不合格整表拒（`E_FIELD_OUT_OF_RANGE`），不要静默忽略坏行。

## [P2-5] `supervisor_judge.py:235` 简报可能张冠李戴

修：简报只接受**已核验事件**（含解析出的 drawing/task/revision），与当前候选严格匹配后才生成；`payload` 缺 `drawing_id` 时不得用调用方图号顶替，宁可不匹配。

## 硬规矩

1. 只写上面七个路径（+ 自己 `draft.md`/`run/`）。`doctor.py`、`channel_adapter.py`、`process_tree.py`、`next.py`、图纸/账本/PRD/ARCH/评审/配置一律不碰；不 Git。
2. 既有断言一条不许改弱。必须全绿：`tests.test_m10_redispatch`（6+）、`tests.test_worker_entry` **27/27**、`tests.test_m10_preflight` **28/28**、`tests.test_channel_adapter` **11/11**，以及你改动模块的既有套件（`ledger_shapes` / `supervisor_converge` / `worker` 相关，自己找并跑）。
3. 两段式：写 `dispatch/DRW-0048/T03/draft.md`（`STATUS: draft`），不写 `report.md`；写完即 idle。
4. 不许为过测试把断言改松；不许 skip。

## 证据（落 `run/r3-*.out`）

```bat
<py> -X utf8 -m unittest tests.test_m10_redispatch -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m unittest tests.test_m10_preflight -v
<py> -X utf8 -m unittest tests.test_channel_adapter -v
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/flow_model.py src/codist/supervisor_judge.py src/codist/worker.py src/codist/ledger_shapes.py src/codist/supervisor_converge.py tests/test_m10_redispatch.py dispatch/M9/redispatch-list.json
```

## draft.md

```
STATUS: draft
## 五条逐条处置（P1-1/P1-2/P1-3/P2-4/P2-5：改了什么、哪个用例证明）
## 两个新符号的实现位置（block_code_table_violations / active_block_codes）
## 关联套件数字（含你额外跑的那些）
## 写集原始输出
## 还没做
```
