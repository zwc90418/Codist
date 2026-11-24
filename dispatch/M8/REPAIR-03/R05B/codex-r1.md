**P0**：无  
**P1**：无  
**P2**：无。Round 7 唯一项已清零：`src/codist/channel_adapter.py:227` 先判裸 NUL，命中即短路，不再匹配拒绝短语。`tests/test_channel_adapter.py:533` 覆盖了成功回执后追加 `b"\x00auto-denied\n"` 的场景，并断言终态为 `terminal_state_unverifiable`，而非 `session_failed`。

**四项复核**
1. **argv 与极性：通过。** `src/codist/channel_adapter.py:201` 将完整 prompt 和回执要求作为单个 `--print=<text>` 参数传入，与 `dispatch/M8/tools/run_worker_agy.py:48` 的传参方式一致。只读用 `--mode plan --sandbox`，不绕过权限；写入用 `--mode accept-edits --dangerously-skip-permissions --add-dir <root>`，不加 `--sandbox`。
2. **假绿拦截：通过。** `src/codist/channel_adapter.py:249` 能拦住已知的 agy 拒绝诊断，即使退出码为 0；正常 JSON 工具输出或 `response` 引用同样短语不会被误杀，见 `tests/test_channel_adapter.py:466`。边界是：stderr 或裸文本 stdout 中的拒绝短语按诊断处理，不区分引用语境。
3. **行数：通过。** `Get-Content` 与 `rg --count '^'` 分别核得 `src/codist/channel_adapter.py` 恰为 **400 行**。未拆文件，已跟踪差异不涉及 ARCH 或棘轮。
4. **其他通道与写集：通过。** 对照 HEAD，未发现 codex、dsh、custom-cli、fake 的行为变化或新增错误码。`src/codist/channel_adapter.py:400` 仍由 `def execute` 在调用时转发到 `_default.execute`。已跟踪改动仅有指定的源码和测试文件，暂存区为空。

本次仅作只读静态复核，未修改文件，未运行测试套件或 `doctor`。

**VERDICT: PASS** — P0: 0 / P1: 0 / P2: 0