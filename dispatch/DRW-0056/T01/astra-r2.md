verdict: fail

R1 的 8 项中，7 项已关闭，1 项仍未关闭。T01 不能收口的首要原因是：**非模拟通道即使没有返回执行结果，共享传输仍可能凭答卷文件生成一条成功的真实尝试记录。**

本轮仅静态读取 T01 相关文件及 Git 差异，未写文件、未运行测试或门禁。已核对 `review.py` 相对 `HEAD` 零改动；`review_channel.py` 增 26、删 60，净减 34 行，现为 1368 行；`review_transport.py` 为 319 行。两项行数预算均满足。现场测试绿灯按所给摘要引用，不作本轮复跑结论。

**R1 逐项复核**
- **P1-1｜已关闭。** 两个公开入口均无 `plan` 参数；主组由 `readonly_group` 核对探针和凭据，回退组在执行前核对 `readonly_proof`。签名断言及无凭据 `custom-cli` 不调用 runner 的反例均已落盘。见 `src/codist/review_transport.py:130`、`src/codist/review_transport.py:224`、`tests/test_doc_review_run.py:84`、`tests/test_doc_review_run.py:235`。
- **P1-2｜已关闭。** `fake` 的记录只进 `simulated_attempts`，并在取退出码前强制置为 `None`。C-02 经过真实适配器的 `fake` 分支，核对了 runner 调用为零、真实尝试为空及模拟退出码为空。见 `src/codist/review_transport.py:207`、`tests/test_doc_review_run.py:326`。下列新 P1 涉及**非模拟**通道，是另一条路径。
- **P1-3｜已关闭。** `review_transport` 不再导入 `channel_adapter`；适配器绑定移至 `src/codist/review_channel.py:669`。R1 指出的三模块环已断开。新增 AST 断言本身仍有一处漏检，列为 P3。
- **P2-1｜已关闭。** `execute` 直接抛 `TimeoutExpired` 或 `OSError` 时，会记录分类原因、保留空退出码并继续回退；`RuntimeError` 不被该层吞掉。见 `src/codist/review_transport.py:250`、`tests/test_doc_review_run.py:483`。但捕获范围还包住了请求构造，见下列 P2。
- **P2-2｜已关闭。** 成功尝试的摘要固定取 `sha256(raw)`，返回的也是同一份 `raw`。规范化解码用例明确断言解码文本与原字节不同，并从原字节重算摘要；C-03 也复核了序列化后的精确值。见 `src/codist/review_transport.py:293`、`tests/test_doc_review_run.py:194`、`tests/test_doc_review_run.py:431`。
- **P2-3｜已关闭。** 模块文档区分适配器扫描预算和候选答卷预算；循环在 `decode` 前拒绝超长候选。64 字节反例只断言解码未发生，不再被当作底层只读取 64 字节的证明。见 `src/codist/review_transport.py:3`、`src/codist/review_transport.py:285`、`tests/test_doc_review_run.py:213`。
- **P2-4｜仍未关闭。** 盘符、冒号、分隔符、尾空格／点和常见设备名已拒绝，普通路径的父目录也已检查；但仍有 Windows 保留设备名能原样交给题面回调。见 `src/codist/review_transport.py:107`、`tests/test_doc_review_run.py:243`。
- **P3-1｜已关闭。** `plan_readonly` 与 `is_pure_fixture` 均恢复了 `dict` 判定，`MappingProxyType` 不再触发纯夹具模式。见 `src/codist/review_transport.py:132`、`src/codist/review_transport.py:144`、`tests/test_doc_review_run.py:253`。

**P0**
- 无。

**P1**
- **缺少执行结果仍可记为真实成功。** `src/codist/review_transport.py:268` 对 `exec_result is None` 不作失败处理；非模拟 `custom-cli` 随后仍可在 `src/codist/review_transport.py:279` 读取 `answer_file`。只要文件可解码，`src/codist/review_transport.py:292` 就会补出 `terminal="succeeded"`，写入真实 `attempts`；此时退出码为空、原因也为空。答卷文件只能证明有内容，不能证明执行成功。**最小修法：** 非模拟组缺少执行结果时，在读取候选前记录“执行结果缺失”并回退；仅为旧 `fake` 夹具保留必要兼容。补“有效答卷文件＋`execute` 返回 `None`”反例，断言不得产生成功尝试。

**P2**
- **Windows 设备名仍可进入题面（R1 P2-4 残余）。** `src/codist/review_transport.py:107` 的手写集合不含 `CONOUT$`、`COM¹` 等保留名；`src/codist/review_transport.py:243` 的父目录和名称比较是词法检查，识别不了设备名。**最小修法：** 用兼容项目最低 Python 版本的 Windows 保留名判定，在所有宿主上一致执行；为 `CONOUT$`、`COM¹.txt` 补反例，并断言题面回调未调用。
- **请求构造失败被记成进程启动失败。** `src/codist/review_transport.py:249` 把 `io.request(...)` 和 `io.execute(...)` 放在同一个 `try`。若请求工厂抛 `OSError`，执行器一次都没收到请求，却会生成 `process_launch_failed` 真实尝试并回退。**最小修法：** 先构造请求，再仅围住 `io.execute` 捕获启动和超时异常；补请求工厂抛错、执行器零调用的反例。
- **畸形探针破坏旧 code 包装器的错误契约。** `src/codist/review_channel.py:682` 现在先调用 `is_pure_fixture`；`src/codist/review_transport.py:144` 对非空 `actual_group` 直接调 `.get()`。若该字段误为字符串或列表，新路径抛 `AttributeError`；旧路径先经 `readonly_group`，会按 `/reviewer/channel` 返回 `LensError`。**最小修法：** 识别夹具前先确认 `actual_group` 是字典，否则交回既有主组校验；补错误类型与路径断言。
- **适配器诊断被当作答卷交给解码器。** `src/codist/channel_adapter.py:417` 把 `custom-cli` 的超限错误表示为 `(output_error, b"")`；`src/codist/review_transport.py:284` 不区分诊断与正文，只检查字节数。接受空文本的解码器因此能把“输出过大、未取得正文”变成成功，并生成空串摘要。**最小修法：** 在 T01 的读取绑定处区分诊断和正文，诊断只进入失败原因、不调用 `decode`；补原生适配器超限且解码器零调用的反例。
- **直接超时异常会把命令内容带入收据。** `src/codist/review_transport.py:251` 将完整异常转成文本，再截取写入 `reason`。`TimeoutExpired` 的文本包含 `cmd`；截短不是脱敏，位于命令前部的参数仍会进入失败记录及回退摘要。**最小修法：** 只记录稳定错误类和超时值，不拼接命令或原始异常文本；用带标记参数的超时异常断言标记不进入收据。

**P3**
- **防环断言漏查 `ImportFrom.module`。** `tests/test_doc_review_run.py:87` 只收集 `alias.name`；若以后写成 `from .channel_adapter import ExecRequest`，测试只看到 `ExecRequest`，会漏掉重新引入的依赖边。当前源码没有这条边。**最小修法：** 同时检查 `ast.ImportFrom.module` 与导入名称，用两种合法导入写法验证断言。

P0=0, P1=1, P2=5, P3=1  
verdict: fail