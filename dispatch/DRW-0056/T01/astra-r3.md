verdict: fail

R2 的 7 个原始反例均已关闭，但 T01 仍有 3 个可由源码确认的问题：不完整的执行结果仍能生成真实成功记录，空备用文件仍能充当答卷，原生适配器返回超时结果时仍可能把敏感参数带入收据。

本轮仅静态读取文件并检查 Git 差异，未写文件、未运行测试或门禁。`review.py` 相对 `HEAD` 零改动；`review_channel.py` 增 31、删 60，净减 29，现为 1373 行；`review_transport.py` 为 336 行。两项均符合 T01 预算。

**R2 逐项复核**
- **P1-1｜已关闭。** 非模拟组返回 `None` 时，在读取候选前记录 `failed / missing_exec_result / exit_code=None` 并回退。C-02 确实先写入有效答卷，再断言失败且解码器调用零次。见 `src/codist/review_transport.py:276`、`tests/test_doc_review_run.py:387`。
- **P2-1｜已关闭。** Windows 设备名判定使用 `ntpath.isreserved`，低版本回退至 `PureWindowsPath.is_reserved()`；校验早于题面回调。C-01 覆盖 `CONOUT$`、`COM¹.txt`、`CON .json` 并检查回调零次。见 `src/codist/review_transport.py:93`、`tests/test_doc_review_run.py:253`。
- **P2-2｜已关闭。** 请求构造位于 `try` 外，捕获范围只包含 `io.execute`；C-04 断言请求工厂的 `OSError` 向外传播且执行器零调用。见 `src/codist/review_transport.py:256`、`tests/test_doc_review_run.py:583`。
- **P2-3｜已关闭。** `_chosen_kind` 不再对非字典 `actual_group` 调用 `.get()`；畸形探针交回原选组校验。C-01 经 `review_once` 断言 `LensError` 及路径 `/reviewer/channel`。见 `src/codist/review_transport.py:112`、`tests/test_doc_review_run.py:270`。
- **P2-4｜已关闭。** 适配器的 `output_file_too_large` 等诊断不在正文白名单内，不进入解码器；非 `codex`/`agy` 的独立备用答卷路径仍保留。C-01 使用原生适配器及宽松解码器断言零调用。见 `src/codist/review_channel.py:669`、`src/codist/review_transport.py:297`、`tests/test_doc_review_run.py:279`。
- **P2-5｜已关闭（直接抛异常路径）。** 两个 `except` 分支均不拼接命令或异常原文；C-04 检查敏感标记未进入尝试原因、失败原因或汇总。见 `src/codist/review_transport.py:259`、`tests/test_doc_review_run.py:561`。适配器**返回失败结果**是另一条路径，见本轮 P2。
- **P3-1｜已关闭。** AST 检查同时采集 `Import` 名称、`ImportFrom.module` 与导入别名的原名，两种相对导入写法均有自校验。见 `tests/test_doc_review_run.py:34`、`tests/test_doc_review_run.py:100`。

**P0**
- 无。

**P1**
- **非空但缺失成功状态的结果仍可记为真实成功。** `src/codist/review_transport.py:284` 将缺失的 `ok` 默认为 `True`，`src/codist/review_transport.py:309` 又将缺失的终态默认为 `succeeded`。具体地，非模拟执行器只返回带有效 `last_message` 的对象，`src/codist/channel_adapter.py:416` 就会交付正文；解码成功后产生 `ok=True` 的真实尝试，尽管执行器从未报告成功。**最小修法：** 非模拟组读取候选前要求显式布尔成功状态及有效成功终态；字段缺失或矛盾则记录无效执行结果并回退，不调用解码器。保留确有执行结果但无退出码时的 `None` 语义。

**P2**
- **零字节备用文件仍能生成成功答卷。** `src/codist/review_transport.py:297` 仅检查读取值不是 `None`，因此 `b""` 也被追加为候选；`src/codist/review_transport.py:305` 随即将其交给解码器。使用 C-01 已有的宽松解码器，真实 `custom-cli` 退出 0、无正文、仅留下空备用文件，就能返回成功及空串摘要，违反 T01 的“无答不返回成功”。**最小修法：** 在统一候选循环中先检查长度上限，再跳过空或纯空白正文；补“空备用文件＋宽松解码器”反例，断言失败且解码零次。非空有效备用答卷仍应可用。
- **原生适配器返回超时结果时，`stderr` 仍可能进入收据。** `src/codist/review_transport.py:285` 对失败结果调用通用摘要；`src/codist/channel_adapter.py:470` 会把 `stderr` 前缀拼入摘要。若 CLI 先向 `stderr` 回显敏感参数再超时，适配器返回的 `process_timeout` 不经过已修复的 `except` 分支，标记仍可进入 `attempts`、`failures` 和耗尽后的 `summary`。**最小修法：** 对返回型 `process_timeout`、`process_launch_failed` 也只序列化固定分类和数值字段，不附 `stderr`；补原生 runner 写入标记后超时的反例。

**P3**
- 无。

P0=0, P1=1, P2=2, P3=0  
verdict: fail