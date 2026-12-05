# DRW-0048/T03 只读评审（gpt-6.2-astra）

对象：`DRW-0048` **rev8** / T03（REQ-190 / AC-216，显式重派 + `BLOCK_CODE_TABLE@2` + 重派清单 + 入口守卫）。
**不跑测试、不改文件、不写 Git。**

## 事实

- 写集五个路径：`src/codist/flow_model.py`、`src/codist/supervisor_judge.py`、`src/codist/worker.py`、`tests/test_m10_redispatch.py`（新）、`dispatch/M9/redispatch-list.json`（新）。
- 候选：`dispatch/DRW-0048/T03/code.diff`（6 绑定，`diff_hash 81a08730…`）+ `code-bundle.json`。
- 督导实测：`tests.test_m10_redispatch` **6/6**、`tests.test_worker_entry` **27/27**、`tests.test_m10_preflight` **28/28**、`tests.test_channel_adapter` **11/11**、`drawing check` pass；`git status` 恰为五条声明路径。
- 背景：T03 run1 曾正确阻塞（入口无裁决接缝），督导升 rev8 把 `worker.py` 交给 T03，并要求守卫拒绝 `next` 的**历史 fallback**（`next._latest_drawing_for` 在没有开放候选时返回已关闭图）。

## 必答问题

1. **码表版本**：`flow_model` 是否 `BLOCK_CODE_TABLE@1` 恰好八码、`@2` 才收第九码 `BLOCK_NO_ROUTE` 且只在 task scope？版本是否**只从显式字段读**、不从任务字段推断？@1 回放是否原样可读？缺版本/未知版本/@1 附第九码是否都只报 `E_FIELD_OUT_OF_RANGE`？
2. **裁决**：`supervisor_judge` 的重派裁决是否只认**现行 current 写权**（历史 `task.activated` 不算授权）、拒绝已关图/已受理/写集漂移？是否**不写 current**？简报数据是否与清单/事件同源？
3. **入口守卫（D-05）**：`worker._dispatch_route` 是否在**探通道之前**拒绝——已关图、任务已终结（`task.completed/accepted/blocked`）、版本与活动 pin 不符、以及 `next` 的**历史 fallback**？拒绝时是否零通道调用、零子进程、账本零新增事件？清单是否仍**不授予写权**（只作候选数据）？
4. **清单（D-04）**：顶层数组、三必含键（`drawing_id`/`task_id`/`revision`）、按图号任务号排序、每个 `(drawing, task)` 唯一；写集摘要与阻塞码/码表版本字段是否只是数据、不被当授权？路径是否仓内固定路径且拒绝链接重定向（若 T04 已做，这里是否被绕过）？
5. **测试诚实性**：六个方法名是否逐字保留？C-01 是否真的覆盖三态（活任务通过、历史/fallback 拒、版本不匹配拒）？有没有为变绿删改既有断言、或把 worker 的守卫测成"永远绿"？`tests.test_worker_entry` 是否仍 27/27（因为改了 `worker.py`）？
6. **副作用**：有没有碰 `next.py`、`doctor.py`、`channel_adapter.py`、`process_tree.py`、图纸、账本、PRD、ARCH、配置？

## 输出

```
P0: n
P1: n
P2: n

## 六问裁定
1.
2.
3.
4.
5.
6.

## Findings
- [P?] `file:line` — 问题、证据、建议修法

## 结论
pass / fail
```
