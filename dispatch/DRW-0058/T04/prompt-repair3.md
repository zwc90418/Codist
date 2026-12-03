# T04 三次收尾：关闭 R8 的 F04-1（P1）与 F04-2（P2）

只改 `src/codist/gate_pairing_core.py` 与 `tests/test_m10_gate_hardening.py`。不要碰 ARCH、`tests/test_m10_waiver.py`、图纸、账本或禁改文件。

## 事实

`dispatch/DRW-0058/T04/astra-r8.md`：
- **F04-1（P1）**：`--tb=native -rN` 无外层短摘要时，外层 `RuntimeError` 的 exception note 附一段以 `AssertionError` 结束的完整 traceback；解析器把 note 的 traceback 当成真实断言失败，正式消费端会生成 `runner_failed=True`。
- **F04-2（P2）**：`_PT_COLLECT_BAD_RE` 在整个失败正文搜 `Interrupted`；真实断言消息含 `Interrupted` 也被误拒。

## 最小修法（不要扩大）

1. **F04-1**：无外层短摘要的 native 输出，只要出现**多段 traceback** 或 exception note（无法区分真实异常链与附注），一律**拒绝取证**（返回 False/缺口），不要尝试解析 note。单段、无附注的普通 `AssertionError`/`Failed` 仍可放行。补：带嵌套异常链 note 的 `RuntimeError` 拒绝；普通单例断言仍通过。
2. **F04-2**：收集错误/中断标志只认 pytest 的报告标题或终局状态行，不扫描整段正文。补：断言消息含 `Interrupted` 的真实失败仍被接受；真实 collection error 仍拒绝。

## 自证

- `tests.test_m10_gate_hardening`、`tests.test_m10_gate_consistency` 全绿；C-10/C-11 逐条 0。
- 行数 `gate_pairing_core ≤360`、`test_m10_gate_hardening ≤400`；写集内 `git diff --check` 0。
- 写 `dispatch/DRW-0058/T04/report-repair3.md`（`STATUS: done`），列出改动、命令/退出码、行数。
- 不做自评审、不 commit；督导跑 R9。
