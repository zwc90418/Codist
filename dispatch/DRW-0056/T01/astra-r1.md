verdict: fail

T01 已把两条调用路径收敛到一个执行循环，`review.py` 零改动，三个文件的行数也符合预算。不能收口的原因在 **T01 自己的传输边界**：公开入口可跳过只读校验，未启动进程的 `fake` 通道会产生退出码 `0` 的尝试记录，而且新模块进入了间接依赖环。以下为只读静态评审；未修改文件、未运行测试或门禁。现场绿灯按所给摘要引用。

**P0**
- 无。

**P1**
- `src/codist/review_transport.py:149`：公开的 `readonly_transport` 接受外部 `plan`。只要传入非空 `proof`，执行循环在 `src/codist/review_transport.py:177` 就跳过校验；既不核对该组是否匹配探针，也不验证它有只读凭据。请求虽传 `read_only=True`，但 `custom-cli` 实际使用配置里的命令模板，这个布尔值不能代替校验。**最小修法**：从公开入口移除可注入的 `plan`，让共享入口自己选组；若 code 包装器需要 `pure_fixture`，单独共享其判定，不接受调用方提供的凭据。补一个无只读凭据时 runner 调用次数为零的反例。
- `src/codist/review_transport.py:164`：尝试记录把适配器返回的整数直接当成实际退出码。`src/codist/channel_adapter.py:288` 的 `fake` 分支**不调用 runner**，却返回 `exit_code=0`；即使随后因无答卷被拒绝，传输仍会导出一条退出码为 `0` 的尝试。这不是探针冒充答卷，而是夹具返回值冒充进程退出事实，直接违反 `done_when`。**最小修法**：保留旧 code 夹具的返回行为，但将已知模拟执行与真实尝试分开，不向真实执行证据写入模拟退出码。补测“runner 未调用 ⇒ 无真实退出码”，不能只测仅探针路径。
- `src/codist/review_transport.py:146`：实际导入链是 `review_channel → review_transport → channel_adapter → review_channel`；首条边在 `src/codist/review_channel.py:10`，末条边在 `src/codist/channel_adapter.py:16`。函数内导入避免了初始化时报错，并没有消除 R2 的生产依赖环。`channel_adapter` 属于 `io` 层，**这里不是越层，是成环**。**最小修法**：在现有 `review_channel#readonly_transport` 装配入口绑定适配器操作，将执行、探针和读取操作传给中性循环，移除 `review_transport → channel_adapter` 的导入边；无需改适配器。

**P2**
- `src/codist/review_transport.py:200`：公开入口允许注入 `execute`，但它若直接抛出启动或超时异常，就不会生成本次尝试、不会回退，前面已收集的尝试也无法返回。C-04 验证的是 **runner 抛错、适配器转换成 `ExecResult`** 的路径，不是 `execute` 直接抛错。**最小修法**：在执行边界只捕获已约定的启动／超时异常，记录 `exit_code=None` 和分类原因后继续；不要把任意编程错误吞成通道失败。
- `src/codist/review_transport.py:71`：`answer_sha256` 的哈希对象随解码返回类型改变：返回 `dict` 时哈希 `raw`，返回 `str` 或 `bytes` 时哈希解码值。同一份通道答卷换一个等价解码器，收据就可能无法用 `TransportResult.raw` 复核。测试在 `tests/test_doc_review_run.py:149` 只断言非空。**最小修法**：固定该字段绑定一种明确的字节表示；传输层可直接绑定其返回的 `raw`。测试应断言精确摘要，并覆盖会规范化文本的解码器。
- `src/codist/review_transport.py:211`：`max_bytes` 是可靠的 **decode 前上限**，不是各通道统一的**实际读取上限**。例如 `src/codist/channel_adapter.py:416` 的 `last_message` 路径不按该参数裁限，AGY 日志扫描也使用适配器自身的预算。C-01 的 64 字节反例证明了解码器未被调用，不能证明通道只读取了 64 字节。**最小修法**：区分并明确“适配器扫描预算”和“候选答卷预算”；若要求两者都服从调用级 `max_bytes`，需提供支持该上限的读取接缝，不应以现有测试宣称双层均已证明。
- `src/codist/review_transport.py:144`：`answer_file` 的“纯文件名”校验遗漏 Windows 盘符相对名和含冒号的名称。后续读取有根目录保护，但 `src/codist/review_transport.py:197` 会先把生成的路径交给题面回调，因此不能保证交给回调的是临时目录下的普通文件路径。**最小修法**：在构造题面前拒绝盘符、冒号和保留设备名，并核对候选路径的父目录就是本轮临时目录。

**P3**
- `src/codist/review_transport.py:97`：旧实现仅对 `dict` 识别 `fixture`，新实现扩大到所有 `Mapping`。普通 CLI 字典不受影响，但只读映射形式的探针结果现在会触发单组截断，并使 code 解码关闭严格形状校验，因此不能声称所有输入完全等价。**最小修法**：保留原 `dict` 判定，或把输入类型扩展作为显式契约变更并补测。

**契约核对**
- **C-01 / X-01：传输正例符合。** `tests/test_doc_review_run.py:77` 核对四类题面、实际只读参数、code 三栏返回，以及超限不进 decode；不证明读取阶段也遵守同一字节预算。
- **C-02 / X-02：指定场景符合。** `tests/test_doc_review_run.py:204` 区分仅探针和退出 `0` 却无合格答卷；旧包装器仍抛 `LensError(E_FIELD_MISSING, "/lenses", …)`。这不能排除实际调用 `fake.execute` 时生成模拟退出记录。
- **C-03 / X-03：指定场景符合。** `tests/test_doc_review_run.py:295` 断言原生 runner 调用顺序、`[7, 0]`、成功组身份和 `fallback_from`。该用例传入绑定的 `adapter.execute`，不经过默认回退探针分支；既有 `tests/test_review_channel.py:2079` 另有失败回退探针用例。静态上，探针失败分支先 `continue`，不会追加 `TransportAttempt`。
- **C-04 / X-04：指定场景符合。** `tests/test_doc_review_run.py:350` 逐项核对 `[null, 9, null]`、终态和原因。`src/codist/review_transport.py:172` 用 `type(raw_exit) is int`，不会把 `bool` 记成整数退出码；但类型检查不能识别来源为模拟的整数 `0`。
- **D-01：部分符合。** 已提供中性题面与 decode 回调，只有一套选组、执行、回退、限量交付循环；尝试记录具备要求的字段。`arch/ARCH-0001.md:2915` 确认模块为 `io/existing`，实测 244 行，未超过 400 行。只读凭据、真实退出证据和无环要求尚未满足。
- **D-02：主体符合。** `src/codist/review_channel.py:668` 保留 `_readonly_proof` 导出，并提供声明要求的 `readonly_transport`；`review_once` 保留 code 题面、解码和异常包装。对常规字典输入，候选顺序、成功后的 `initial_group*` / `actual_group*` / `fallback` / `fallback_probes` 原地更新及 stderr 回退日志均保留。`git diff` 为增 19、删 60，净减 41，1402→1361，落在目标区间。完全等价的例外见 P3。
- **D-03：符合四个指定用例的范围。** `tests/test_doc_review_run.py:40` 的四个方法名与图纸逐字一致；执行替身位于原生 `ChannelAdapter(runner=...)` 接缝，观察请求的包装器仍转调真实适配器，`setUp` 禁用 socket。文件共 392 行，开头明确标注“传输前置，端到端由 T03 验证”，没有冒充注册验收。
- **`must_not` / `done_when`：禁改项符合，收口条件不符合。** `src/codist/review.py:991` 仍经 `review_once` 调用；`review.py` 相对 HEAD 零改动，未见本变更修改适配器、既有 rubric、`reviewers.json` 或顶层 `exits[]`。没有第二套执行循环，也没有行数超支。阻断项是传输自身的只读与证据边界，不是缺少 T02 文档执行器或 T03 CLI／注册门。

P0=0, P1=3, P2=4, P3=1  
verdict: fail