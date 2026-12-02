verdict: fail

**R4 逐项复核**
- **P2-1｜已关闭。** `src/codist/review_transport.py:356` 先检查字节上限，再调用 `src/codist/review_transport.py:98` 的空白判定；全角空格会被过滤，无法解码为 UTF-8 的字节不会被误判为空白。C-02 在 `tests/test_doc_review_run.py:441` 加入 `U+3000`，并在 `tests/test_doc_review_run.py:466` 断言失败、解码器零调用、终态为 `empty_output`。
- **P2-2｜已关闭。** `src/codist/review_transport.py:300` 和 `src/codist/review_transport.py:309` 分别固定超时与启动失败的终态、错误码；两条路径都不把另一字段的原文传入原因，退出码仅接受严格的 `int`。`tests/test_doc_review_run.py:667` 构造了两种交叉字段污染，`tests/test_doc_review_run.py:677` 核对了尝试记录、失败记录和汇总。
- **P2-3｜仍未完全关闭。** 原报的缺字段反例已修复：`tests/test_doc_review_run.py:706` 构造不完整失败结果，`tests/test_doc_review_run.py:717` 断言首组记为 `invalid_exec_result`、次组成功。但普通失败分支只检查 `exit_code` **存在**，未检查其**类型**，详见下项。

**本轮 Findings**
- **P0：** 无。
- **P1：** 无。
- **P2：** `src/codist/review_transport.py:319` — 普通失败结果若含 `terminal="failed", error="exec_failed", stderr=None, exit_code="MARKER"`，会通过校验。`src/codist/channel_adapter.py:469` 随后把 `MARKER` 拼入摘要：结构化退出码虽为 `None`，`attempt.reason`、`failures` 以及回退耗尽时的 `summary` 却带有原文。**最小修法：** 在调用摘要前要求 `exit_code is None` 或 `type(exit_code) is int`，否则走现有 `invalid_exec_result` 分支；在 C-04 补字符串退出码反例，断言标记不进入记录且下一组仍可执行。
- **P3：** 无。

仅作静态复核，未写文件、未运行测试或门禁。相对 `HEAD`，`review.py` 无改动，`review_channel.py` 增 31、删 60，现为 1373 行；`review_transport.py` 为 394 行，均符合 T01 行数约束。

P0=0, P1=0, P2=1, P3=0  
verdict: fail