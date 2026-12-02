# DRW-0048/T03 · run2：`worker.py` 已进写集，按你的解阻方案接线（图纸 rev8）

你 run1 的 `blocked.md` 判断正确、复现到位。督导据此**升图纸 rev8**：
- T03 写集新增 **`src/codist/worker.py`**（交付物 **D-05**）；
- `EP-03` 的调用链穿过 T04 属主的 `worker#main`，已按 @5 规则补 `resolution_by: ["T04"]`；
- 事件：`drawing.validated` rev8、`task.activated` 1373、`drawing.activated` 1374。

现在写集是**五个路径**：`src/codist/flow_model.py`、`src/codist/supervisor_judge.py`、`src/codist/worker.py`、`tests/test_m10_redispatch.py`（新）、`dispatch/M9/redispatch-list.json`（新）。

## D-05 要实现的守卫（你自己在 blocked.md 里写的那套，照做）

在 `_dispatch_route`（`src/codist/worker.py`）匹配清单项之后、探通道之前：
1. **拒绝历史 fallback**：`next._latest_drawing_for` 在没有开放候选时会返回**已关闭图**的注册记录，于是 `facts.current_task` 可能是历史任务。判据：目标图不得处于 `drawing.closed` 状态（以账本事件为准，`drawing.reopened` 可解）。
2. **要求活的 current 授权**：存在该 `(drawing, task, revision)` 的 `task.activated`，且其后没有 `task.completed` / `task.accepted` / `task.blocked`；`revision` 必须等于当前活动 pin 的图版本。
3. **交 `supervisor_judge` 裁决**（你这轮 D-01 交付的那个纯函数）：清单只是候选数据，裁决不通过即拒。
4. 拒绝码 `E_FIELD_OUT_OF_RANGE`，detail 说清「图已关闭 / 任务已终结 / 版本不匹配 / 裁决拒绝」哪一种。
5. **不写 current**（current 只有督导按 REQ-149 写）；不改 `next.py`；不改 `doctor.py`。

## 用例要求（C-01 必须真正覆盖这三条）

- (a) **活任务**：图未关闭 + 该任务 `task.activated` 且未终结 + 清单 revision 等于活动 pin → 裁决通过，`worker run --dispatch-target` 走 fake 通道成功；
- (b) **历史/fallback**：图已 `drawing.closed`（或任务已 `task.accepted`），清单仍列该项 → **拒绝** `E_FIELD_OUT_OF_RANGE`，且**零通道调用、零子进程、账本零新增事件**；
- (c) **版本不匹配**：清单 revision 与活动 pin 不一致 → 拒绝。
- C-02～C-06 按图（`Redispatch` 六个方法名逐字）；C-04 的双开关互斥已在 T04 实现，你只测。

## 硬规矩

1. 只写上面五个路径 + 自己的 `draft.md`/`blocked.md`/`run/`。`tests/test_worker_entry.py`、`doctor.py`、`channel_adapter.py`、`process_tree.py`、`tests/test_m10_preflight*.py` 一律不碰；不 Git、不改图纸/账本/PRD/ARCH/评审/配置。
2. 不许删改既有断言；不许把 `tests.test_worker_entry` 弄红（你改 `worker.py`，必须复跑它并给数字）。
3. 两段式：写 `dispatch/DRW-0048/T03/draft.md`（`STATUS: draft`），不写 `report.md`。
4. 不建宿主 Goal；写完即 idle。

## 证据（全跑，落 `run/r2-*.out`）

```bat
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_explicit_redispatch -v
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_redispatch_guards -v
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_block_no_route -v
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_flags_mutually_exclusive -v
<py> -X utf8 -m unittest tests.test_m10_redispatch.Redispatch.test_v1_readable_and_unversioned_ninth_code_rejected -v
<py> -X utf8 -m unittest tests.test_m10_redispatch -v
<py> -X utf8 -m unittest tests.test_worker_entry -v
<py> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md
git status --porcelain -- src/codist/flow_model.py src/codist/supervisor_judge.py src/codist/worker.py tests/test_m10_redispatch.py dispatch/M9/redispatch-list.json
```

（`<py>` 用你 run1 那个直接解释器；`PYTHONPATH` 需含 `src`，脚本另加仓根。）

## draft.md

```
STATUS: draft
## 改动（五个路径各一行）
## D-05 守卫：三类拒绝各对应哪条用例
## 重派清单形状（逐字段 + 三个必含键）
## 证据（表格：Case / 命令 / 退出码 / 输出文件）
## tests.test_worker_entry 复核数字
## 写集原始输出
## 还没做
```
