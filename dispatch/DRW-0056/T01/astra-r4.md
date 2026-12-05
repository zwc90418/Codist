verdict: fail

R3 指定的反例均已得到处理，非模拟通道也不能再凭缺失的成功状态生成成功收据。但 T01 仍有三条可静态确认的边界路径：纯空白正文可被判成功、超时收据可带入自由文本、不完整的失败结果可中断回退。

**R3 逐项复核**
- **P1-1｜已关闭。** `src/codist/review_transport.py:303` 在读取候选前拒绝非布尔 `True` 或终态非 `succeeded` 的成功声明；`src/codist/review_transport.py:332` 不再替非模拟成功尝试补终态。`tests/test_doc_review_run.py:412` 的四个反例均断言失败、解码零次、`invalid_exec_result` 和空退出码。
- **P2-1｜仍未完全关闭。** `src/codist/review_transport.py:321` 确实先检查长度，再跳过空字节和 ASCII 空白。`tests/test_doc_review_run.py:438` 覆盖了指定的两个反例，`tests/test_doc_review_run.py:479` 也保留了有效备用文件正例。但 UTF-8 正文可以只含非 ASCII 空白，仍会进入宽松解码器，见下方第一项 P2。
- **P2-2｜已关闭原生 `stderr` 路径。** `src/codist/channel_adapter.py:315` 将两类异常转成失败结果；`src/codist/review_transport.py:290` 对它们绕过会读取 `stderr` 的通用摘要。`tests/test_doc_review_run.py:640` 确实先写敏感标记，再让原生适配器返回失败。不过，“只序列化固定分类”在注入执行器路径上仍有独立缺口，见下方第二项 P2。

**P0**：无。  
**P1**：无。

**P2**
- `src/codist/review_transport.py:325`：`bytes.strip()` 不识别全角空格。真实 `custom-cli` 退出 0、无标准输出、备用文件仅含一个 UTF-8 编码的 `U+3000` 时，现有宽松解码器会接受它并生成成功收据。**最小修法：** 保留字节上限前置，对限内、可解为 UTF-8 的正文按字符判断纯空白；把全角空格加入现有备用文件反例，断言 `empty_output` 且解码零次。
- `src/codist/review_transport.py:293`：命中 `terminal == "timed_out"` 后仍原样拼入执行器提供的 `error`；反过来，命中 `process_launch_failed` 后也原样拼入 `terminal`。注入执行器若把启动详情放在另一字段，它仍会进入 `attempts`、`failures` 和 `summary`，不需要经过 `stderr`。**最小修法：** 将这两类结果映射为固定的终态与错误码，收据和摘要共用映射值，只从结果取整数退出码；补另一字段含标记的反例。
- `src/codist/review_transport.py:295`：非模拟执行器返回 `SimpleNamespace(ok=False, terminal="failed")` 时，会先进入普通失败摘要；`src/codist/channel_adapter.py:469` 直接读取不存在的 `error`，抛出 `AttributeError`。本组不留失败记录，下一组也不会执行。**最小修法：** 调用适配器摘要前识别不完整的失败结果，以 `invalid_exec_result` 记录并继续回退；补“首组返回不完整失败、次组成功”的用例。

**P3**：无。

本轮仅读取源码、测试及 Git 差异，未写文件、未运行测试或门禁。`review.py` 相对 `HEAD` 无差异；`review_channel.py` 增 31、删 60，净减 29 至 1373 行；`review_transport.py` 为 359 行，均符合 T01 行数约束。

P0=0, P1=0, P2=3, P3=0  
verdict: fail