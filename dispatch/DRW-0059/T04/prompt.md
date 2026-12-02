# 施工：DRW-0059 rev2 / T04「宿主准入凭证与生产桥单次调用接缝」（repair）

你是施工 worker（agy `gemini-4-neon-high`，high，工作区 `F:\codist`）。图纸 **DRW-0059 rev2 已注册**（`drawing_hash 29b9d79f…`），T04 已激活（seq 1647/1648）。

## 先读

1. `dispatch/M10/investigation-supervisor-bundle.md` —— **唯一设计依据**（逐条按「T01 立刻可执行的修改清单」1–5 做；它同时说明 R3 哪些不用重做）。
2. `drawings/DRW-0059.md` 的 **T04** 块：6 个 step（C-12…C-17）、`D-11…D-14`、`must_not`、`done_when`。
3. 现状：`src/codist/supervisor_bundle.py`（398 行，硬顶 400）、`src/codist/supervisor_wake.py`（400，净增 ≤0）、`tests/test_supervisor_bundle.py`（T01 WIP，3 测试全绿，保留）。

## 要做的事

1. 新建 `src/codist/supervisor_bundle_state.py`（service，≤400）：**宿主独占**的首次准入凭证、材料键、单轮调用 claim。只由宿主写；worker/门禁子进程不可读密钥或替换目录。首绑缺失/回滚 → fail-closed，不当作第一次。
2. 改 `supervisor_bundle.py`：受管识别改**三态**（已确认不受管 / 受管匹配 / 证据冲突或缺失）；后两者零通道调用，禁止回退原评审。材料键补全：基线摘要、受审快照（排序后的路径+前后哈希+长度+模式）、diff 原始字节摘要、图纸 pin、门禁实际输入摘要（`.codist/agents.json`、账本 head 等）。先判旧请求再判材料，材料还原/漂移统一 `E_REVIEW_RECORD_STALE`。
3. 生产桥（`_wrapped_run`）与独立入口 `handle_request` **共用**同一持久轮次 claim；同轮换请求字节不得二次调用；崩溃后结果未知不得自动重派；冷启动按受管处理。
4. 门禁输入只读副本 + 独立输出目录；清单作为最后提交点，发布前新增路径不得到达消费者。
5. `supervisor_wake.py` 仅薄挂接，净增 ≤0。

## 禁止

- 不把 `run/` 或调用方自报字段当权威；不新增事件类型、不改队列 schema；不改 `review*.py`、`closure*.py`、`drawing*.py`、`worker.py`、`channel_adapter.py`、`process_tree.py`、`code_bundle.py`。
- 不删 `tests/test_supervisor_bundle.py` 原有 3 条业务断言（可改实现耦合断言）；新测试放 `tests/test_supervisor_bundle_state.py`。

## 自证（命令 + 退出码 + 输出贴 report）

```
py -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_known_dispatch_wrong_run_never_falls_back
py -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_cold_managed_bridge_without_producer_calls_no_review
py -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_missing_or_rolled_back_first_binding_fails_closed
py -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_same_diff_different_baseline_or_drawing_pin_is_stale
py -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_real_bridge_restart_rebuilds_without_second_review
py -X utf8 -m unittest tests.test_supervisor_bundle_state.BundleState.test_gate_input_is_read_only_with_separate_output
py -X utf8 -m unittest tests.test_supervisor_bundle tests.test_supervisor_wake
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .
(Get-Content src/codist/supervisor_bundle.py).Count; (Get-Content src/codist/supervisor_bundle_state.py).Count; (Get-Content src/codist/supervisor_wake.py).Count
git diff --check
```

## 评审与回执

- 自评审：`py -X utf8 scripts/review.py --prompt-file dispatch/DRW-0059/T04/review-task-r1.md --out dispatch/DRW-0059/T04/astra-r1.md --model gpt-6.2-astra --effort high --timeout 2400`
- `pass` 前只写 `blocked.md`；pass 后 `report.md`（首行 `STATUS: done`）：①三态与凭证权威 ②材料键字段 ③共用 claim 的路径 ④6 条测试退出码与回归 ⑤三个文件行数 ⑥剩余风险。
- 不写账本、不改图纸、不 git commit。
