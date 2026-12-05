# RUN10-FIX r5：M7 收口后的 next 事实已变成 M8（更新陈旧测试前提）

全量套件在 r4 后只剩 **1 条失败**，与本轮教学门无关，但阻塞提交：

```text
FAIL: test_real_root_starts_the_m7_worker_drawing_after_m6_closed
tests.test_next_stage.StageBoundaryTest
AssertionError: 'M8' != 'M7'
```

原因：M7 已在 seq296 收口，`codist.next` 现在按真实派生进入 **M8**；M8 还没有图纸，
所以 `drawing=None`、stage=`drawing`、`ready_task=None`。旧测试钉的是“M7 施工中”的世界。
这是**世界变了**，不是断言被放宽。

## 要做的事

只改 `tests/test_next_stage.py` 的这一个测试（方法名可一并改）：

1. 先复跑并记录真实事实：
   - `py -m codist.next --json`
   - `py -c "from codist import next as n; import json; print(json.dumps(n.collect_facts('.'), ensure_ascii=False))"`
2. 断言改成当前真实根：
   - `facts["milestone"] == "M8"`
   - `facts["drawing"] is None`
   - `next_model.select_stage(facts) == "drawing"`
   - `next_cli._local_stage(facts) == "drawing"`
   - `_ready_task(facts) is None`
   - `preflight_document(facts)["action"]` 含 `写 M8 的第一张图纸`
   - `blocked_by` 恰好是 `["账本没有当前里程碑的 drawing.validated 事件"]`
3. 方法名/docstring 改成“M7 收口后真实根进入 M8 出图”，不要保留“M7 派工”的旧名。
4. 不改 `src/`、不改 `next_model` 行为、不改别的测试。

## 验证

- `py -m unittest tests.test_next_stage -v` -> `dispatch/RUN10-FIX/run/13-next-stage-r5.out`
- `py -m unittest tests.test_worker_contract.Teaching -v` -> `.../14-teaching-r5.out`
- 不用跑全量（督导跑）。

## 边界

只改 `tests/test_next_stage.py` 与 `dispatch/RUN10-FIX/**`；不写 Git、不嵌套 codex。
写 `dispatch/RUN10-FIX/report-r5.md`（首行 `STATUS: done`，≤半屏）与 `receipt-r5.md`（命令+退出码）。
