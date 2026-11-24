# R05-B 自评审任务（Round 8 终审）

你是只读代码评审者。**严禁执行任何修改，严禁运行测试套件（不要跑 unittest/pytest/doctor）**。
请直接读取以下改动文件及 `git diff src/codist/channel_adapter.py tests/test_channel_adapter.py`、`dispatch/M8/tools/run_worker_agy.py`：
- `src/codist/channel_adapter.py`
- `tests/test_channel_adapter.py`

## Round 7 唯一评审项（0 P0 / 0 P1 / 1 P2）已整改，请复核清零

- **P2（含裸 NUL 的 stdout 行优先于拒绝短语匹配）**：`_records(..., raw_non_json=True)` 先判 `nul := b"\0" in raw` 并 `yield None`（触发 `terminal_state_unverifiable`），再在无 NUL 时检查拒绝短语；补测 `nul_with_denied_word_after_green`（成功回执 + `b"\x00auto-denied\n"` → `terminal_state_unverifiable`）。

## 必须逐项回答的四个问题

1. **argv 是否真的把 prompt 传进去、极性是否对**。
2. **假绿拦截会不会误杀正常成功**，同时会不会漏掉真实 agy 假绿。
3. **行数是否守住 400**（核对 `src/codist/channel_adapter.py` 实际行数，确认未拆文件或动 ARCH/棘轮）。
4. **有没有偷偷改别的通道/加错误码**（核对 codex / dsh / custom-cli / fake 通道与错误码集合、`def execute` 动态转发、已跟踪 diff 写集）。

## 输出格式

请按严重级别分节输出 `P0`、`P1`、`P2`（没有则明确写 `无`），每条写明文件路径、行号、问题根因和修复建议，并在末尾给出 `VERDICT: PASS` 或 `VERDICT: NEEDS_FIX` 以及 P0/P1/P2 计数。
