STATUS: blocked

## 阻塞

DRW-0048 rev4 / T03 的 REQ-190、AC-216/c1 要求生产派工路径在启动通道前经过重派裁决：以现行 current 写权精确绑定图、任务、版本，历史激活不是授权。需要修改的调用接缝不在 T03 写集内，按“越界即停”停止施工。

- `src/codist/worker.py:211` 的 `_dispatch_route` 只匹配清单项和 `active_contract/current_task`；`src/codist/next.py:316` 从已注册图纸和历史任务事件投影 current，不提供独立的现行重派授权判据。
- `src/codist/worker.py:234` 的显式分支直接构造执行路线；`_run` 调用 `execute_prepared` 时不带督导 `started`，因而也不走其督导派工上下文校验。新增 judge 纯函数或清单字段不能使此路径调用裁决；在测试里手调 judge 不能证明生产路径受保护。
- 固定时钟离线夹具中，里程碑已收口，任务只有不带 `capability_ref` 的激活事件，没有 `grant.*` 或 `dispatch.*`。真实 `worker run --dispatch-target` 退出 0 并执行一次 fake 通道，既有 judge 校验、事件规划调用均为 0，夹具账本未改。同一入口的双开关对照返回 2 和 `E_FIELD_OUT_OF_RANGE`，明确二选一。本探针不是 C-01 或 C-04 的正式通过收据。

## 解阻

请督导为 T03 补授权接缝，或另派 `worker.py` 属主接线：在 `--dispatch-target` 匹配清单后、通道探测前，使用可由督导独立验证并绑定本次图、任务、版本的现行 current 写权事实执行 judge 裁决；缺授权直接拒绝。清单仍只是候选数据，worker/judge 均不写 current；督导按原有能力入口写。接线后再按图交付 C-01～C-06。

## 证据

复核：账本 seq 1304/1306/1321 对应 PRD rev51、ARCH rev52、DRW-0048 rev4（M10A）；T01/T02 已受理。派工文字的 T04“评审中”已过时：账本 seq 1367 已受理 T04，seq 1368 已激活 T03；这不补足上述生产调用接缝。

`py -X utf8` 首次退出 112（No installed Python found!）；回退到 `%LOCALAPPDATA%ProgramsPythonPython312python.exe`（表中 `<py>`）。需将 `src` 加入 `PYTHONPATH`，否则仓根同名目录导致 `codist.__main__` 无法导入；探针以脚本运行，另将仓根加进 `PYTHONPATH`。

| Case | 命令 | 退出码 | 输出文件（本目录相对路径） |
|---|---|---:|---|
| 图纸门禁 | `<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` | 0 | `run/01-drawing.out` |
| 阻塞复现 | `<py> -X utf8 dispatch/DRW-0048/T03/run/02-probe.py` | 0 | `run/02-probe.out` |
| 写集 | `git status --porcelain -- src/codist/flow_model.py src/codist/supervisor_judge.py tests/test_m10_redispatch.py dispatch/M9/redispatch-list.json` | 0 | `run/03-status.out` |
| C-01～C-06 | 派工给定的六条 `<py> -X utf8 -m unittest … -v` 命令逐条执行 | 各 1 | `run/04-c-01.out` 至 `run/09-c-06.out` |

正式用例因停止施工、未创建 `tests.test_m10_redispatch` 而全部导入失败，没有验收通过。写集状态无条目；原始输出仅有全局 ignore 权限告警（`GIT_OPTIONAL_LOCKS=0`，无 Git 写操作）。未改四个交付路径、任何禁区、current、图纸、账本或计划；未跑全量套件、未自评审，未创建 `draft.md` 或 `report.md`。
