# 评审任务：C8-A r4（时钟收敛 + 封函数体）

先读 `dispatch/C8-A/codex-r3.md`（你上轮判 blocked 的三条）与 `dispatch/C8-A/report-r4.md`。只读；可跑单个测试模块；不跑全量。

本轮把「写时间戳」收敛到新模块 `src/codist/clock.py`（3 个单语句函数），永久例外改成按**函数体源码 SHA-256** 封存。`arch check` 现在有 4 条**已知临时** error（`clock` 尚未进 ARCH `modules`，由督导在 rev21 补），这是预期的，不算新问题。

## 逐条确认

1. **P1-1 是否关掉**：r3 的反例是「保留核准赋值、另加 `if millis % 2: raise`」。现在核准点只剩 `clock.py` 里 3 个单语句函数。请构造：
   - 在 `clock.now_ms` 里加分支/多语句 → 必须报；
   - 在 `uuid7` 里另加一次 `time.time()` 判定 → 必须报；
   - 把 `clock.now_ms()` 的返回值拿去分支（如在 `uuid7` 里 `if clock.now_ms() % 2`）→ 会不会报？如果不会，这算不算仍在门的能力边界内（门只判"读没读墙钟"）？给出边界陈述，不要只判 pass/blocked。
2. **封存的实现是否可靠**：`_calls` 用 `seals[func.end_lineno]` 建表、用 `node.lineno` 查表。请核实：
   - 多行函数里的读钟调用能不能对上自己的封印（会不会因为行号不同而永远对不上）？
   - 函数签名行改动、装饰器改动、docstring 改动是否会被封印看到？
   - 同名函数、嵌套函数、`async def`、类方法会不会串号？
   - 封印哈希用的源码文本切片的行号基准是否正确（1-based AST vs 0-based 列表）？
3. **P2-1 的处置是否可接受**：`tz=timezone.utc` 现在会因封印变化而拒绝。这是"改已核准时钟点必须重新评审"的代价。请判：这是可接受的收紧，还是会造成日常误伤（例如格式化工具、行尾换行、ruff 重排）？给出理由。
4. **P3-1**：`W_ARCH_RATCHET_APPROVED` 的 `fix`、`docs/DRAWING-CODES.md`、历史收据展示（`terminal_rows`）是否一致；退役码是否仍在新图纸闭集之外。
5. **回归面**：`ledger_store.py`/`prd.py`/`dsh_bridge.py` 替换后行为是否等价（特别是 `uuid7` 的毫秒与 `confirm` 的 `at` 格式）；有没有测试实际 patch 了 `datetime.now` 而本轮没跟改。

## 输出

`## P0|P1|P2|P3-N` + 证据（文件:行 / 复现）+ 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。只给问题。
