STATUS: blocked

# DRW-0023 rev6 / T06：`propose(repair)`

**请求督导补登 `tests/test_ledger_view.py` 到 T06 的 `modified`。** 首轮独立自评审 `review-r1.json` 的 P1/R4 要求 L1/L2 只显示由验收派生的提示。从 `ledger_view.build_tier` 移除无依据的 `resume_hints` 注入后，T05 的 `tests/test_ledger_view.py:152` 及 `tests/test_ledger_view.py:175` 的既有假提示断言无法成立；该文件不在 rev6 写集内，不能擅改，也不能保留绕过路径。获准后，将它换成真实临时账本上的暂缓和独立依赖已验收夹具，保留 AC-190 的两层投影、缓存删除重算及不写盘断言。

## 已取得证据（未验收）

- C-01：`py -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume` 退出 1；建文件前真实报 `ModuleNotFoundError`，原始输出 `run/01-c01-red.out`。
- C-02 / AC-191 c1：相同命令退出 0，`Ran 1 test`，`OK`，见 `run/10-c02-final.out`。
- C-03 / AC-191 c2：`py -m unittest tests.test_deferred_resume.DeferredResume.test_no_early_or_retired_resume_hint` 退出 0，`Ran 1 test`，`OK`，包括同图不存在目标不落账的 W-07；见 `run/11-c03-final.out`。以上两条只代表当前夹具通过，不能替代评审指出的场景。
- `py -m unittest tests.test_deferred_resume.DeferredResume` 退出 0（3 项）；账本与派发定向回归退出 0（193 项），见 `run/14-ac191-all.out`、`run/15-ledger-dispatch-final.out`。门禁使用 `PYTHONPATH=src`。
- `py -m codist.arch check arch/ARCH-0001.md` 退出 0，只新增 `deferred_resume.py` 的 planned 告警（共 7 条，另有 3 条既有 ratchet 和 1 条既有预算告警）；见 `run/12-arch-final.out`。

## 评审与下一步

- `py scripts/review.py --prompt-file dispatch/DRW-0023/T06/review-task-r1.md --out dispatch/DRW-0023/T06/review-r1.json --model gpt-6.2-astra --effort high --timeout 900 --retries 2` 已成功产出评审，结论 `fail`（P0=0、P1=3、P2=2）。未写验收回执。
- 除注入旁路外，待修：跨版本恢复后旧提示滚出；旧注册缺 milestone 时按精确版本的已认证图纸判过期；按 seq 统一准入和投影的激活/注册解析；为未限定图号的任务使用同一已验证活动图上下文。不自行扩大写集或更改判据。
- §5 SKIP_EVENT：当前沿用 `task.skipped(kind=deferred)`，`resume_after` 可选，未改写旧记录；兼容及上述接缝须随回归重新复核。
- 实现改动仅在 `deferred_resume.py`、`flow_model.py`、`ledger_shapes.py`、`ledger_core.py`、`ledger_store.py`、`ledger_view.py` 与新建 `tests/test_deferred_resume.py`。等督导补登后继续修复、复评；仅在 `pass` 后写 `report.md`。

---

## 历史：DRW-0023 rev5 / T06 的修图申请（已由 rev6 裁定解决）

**卡点：W-07 要求不存在的同图依赖在跳过写入路径返回 `E_FIELD_OUT_OF_RANGE`，但 rev5 写集未包含该路径。**

- `src/codist/ledger_store.py:309` 的 `Ledger.append` 是现有写入入口。它在 `:323` 只传 `event_type` 和 `payload` 给 `ledger_core.validate_payload`，并未传入 `object` 或已注册图纸的任务清单。`task.skipped` 不走 `:326` 的派发前置校验分支。`src/codist/dispatch.py` 没有独立的 `task.skipped` 写入入口。
- `src/codist/ledger_core.py:662` 的 `drawing.validated` 才有 `task_ids`。同一个跳过 payload 在不同图纸版本可能分别合法和非法。只改当前授权的四个既有文件，无法让实际 append 在写入前取得这份权威事实。仅在单测直接调用新校验函数，或只在 L1/L2 过滤非法记录，都不能证明 W-07 的写入路径成立。

**请求督导补登 `src/codist/ledger_store.py`，或指定已在授权范围内、持有权威任务清单的实际 skip 写入入口。** 补登后，仅在写带 `resume_after` 的 `task.skipped` 时，从同图对应修订的 `drawing.validated.task_ids` 取上下文，写入前调用 `flow_model` 的 payload 校验；旧记录继续走原有无上下文的只读形状校验，不新增状态或事件。

- C-01：`PYTHONPATH=src` 下执行 `py -m unittest tests.test_deferred_resume.DeferredResume.test_accepted_dependency_highlights_resume`，退出 `1`，`ModuleNotFoundError: No module named 'tests.test_deferred_resume'`，符合图纸允许的红态。原始输出及校验值见 `run/01-c01-red.out`、`run/gates.log`。
- C-02/C-03、架构门禁及自评审未运行；未改生产代码、图纸、账本或 Git，未写 `report.md`，不申请验收。
