**Summary & Verdict：`fail`**。T01 的常规首派确实经既有 `WakeService` 零等待直发，但首派没有校验它实际消费的引导；预览也可能展示与实际派发不同的权威内容。两者都影响“督导看过什么，worker 就按什么开工”。

**Counts：`P0: 0 | P1: 4 | P2: 6 | P3: 0`**

静态核实：任务按图纸声明顺序输出；W-01 的非法 ID 和仅在磁盘存在、未注册的 ID 均在写入前以 `E_FIELD_OUT_OF_RANGE` 退出 2。`supervisor.py` 为 397 行，`supervisor_preview.py` 为 338 行；未发现新增的循环折叠 `add_argument`、两模块中的 `current.jsonl` 字面量、service 直接导入 cli，或原六个子命令的分支语义回归。`supervisor_wake.py` 不在差异中，两项能力归属正确，`task.diff` 与 bundle 所列文件及输出哈希相符。本次未改文件、未跑测试；c3/c4/c5 未计入缺陷。

**Findings**
- **F01 | P1 | biz | `src/codist/supervisor_preview.py:133`** — W-02 用关键词猜测自由文本语义。`The registered steps are optional.` 会被接受；合法的 `Update tests using fixtures from drawings/.` 却因写动词与受保护路径同句被拒。应把可执行引导限制为可验证的增量动作与对象，自由备注不解释为授权；用这两个方向的用例锁定边界，而非继续堆关键词。
- **F02 | P1 | biz | `src/codist/supervisor.py:371`** — 首派把 `worker.prepare` 直接传给 `WakeService`。已通过预览的 `task_guidance.md` 若随后被替换，实际派发会拼入替换后的文本；`tests/test_supervisor_preview.py:447` 只证明**再跑预览**会拒绝。应在现有 `prepare` 接缝校验本次已读入的同一份引导，再交给 worker；补“预览后替换、首派拒绝、无 `dispatch.requested`”用例，无须修改 `supervisor_wake.py` 或增加人工等待。
- **F03 | P1 | break | `src/codist/supervisor_preview.py:176`** — 逐级 `lstat` 后，临时文件创建和 `os.replace` 仍重新按完整路径寻址。父目录在检查后被换成链接或 junction，写入可落到预期目录之外；读侧 `:170` 也重新按路径打开，且不拒绝硬链接。应从固定目录句柄完成遍历、打开和替换，核验已打开普通文件的身份及链接数，并覆盖目录交换竞争，而不只测预先存在的链接。
- **F04 | P1 | biz | `src/codist/supervisor_preview.py:222`** — 注入的 `now` 没有约束账本输入：注册 pin 和治理切片使用全量 `verified_events()`，所以早于注册时刻的预览也能看见未来注册或授权。应复用 `ledger_query.load_verified_events(..., now=at)` 的截断结果做选图、验 pin 和治理投影；服务时钟由调用边界注入，不在服务内回退到墙钟。
- **F05 | P2 | arch | `src/codist/supervisor_preview.py:292`** — 预览另造 L1/L2 和 `Authority`：漏掉正式投影已有的 `deferred` 提示，同时在 `Authority` 中额外加入实际首派没有的 `forbidden` 字段。即使输入不变，两端也不是同一份标准提示词。应共用投影与渲染逻辑，并在首派接缝测试中逐段比较静态内容，只排除明确的运行时字段。
- **F06 | P2 | break | `src/codist/supervisor_preview.py:323`** — 引导先替换，图纸哈希后复核。并发变更导致复核失败时，调用方收到拒绝，但新引导已可被首派读取，旧引导也已丢失。应在与权威变更互斥的事务或版本检查下提交；增加竞争用例，断言失败时旧引导字节不变。
- **F07 | P2 | break | `src/codist/supervisor_preview.py:126`** — 16 KiB 上限检查的不是最终落盘字节：恰好 16,384 个 ASCII 字符会在 `:145` 补换行，写入成功、下次预览却拒读。读侧还会先 `read_bytes()` 整体分配，再查上限。应对最终编码字节计限，读取最多 `limit + 1` 字节，并覆盖临界值往返。
- **F08 | P2 | break | `src/codist/supervisor_preview.py:242`** — 图纸不是合法 UTF-8 时，`UnicodeDecodeError` 可穿出 CLI，变成 traceback 和退出 1；相反，`:223` 又把所有账本异常都报成业务拒绝。应区分损坏输入、契约拒绝和系统 I/O 故障，分别映射稳定错误码及退出 2/3，补非法编码和权限错误用例。
- **F09 | P2 | biz | `src/codist/supervisor.py:236`** — 契约所写的 `preview --drawing <ID>` 默认只打印图号、版本和任务数，督导看不到任何提示词；现有正例均使用 `--json`。应让默认文本模式按声明顺序展示每项提示词，保留 JSON 模式，并直接断言无 `--json` 时可通览。
- **F10 | P2 | arch | `dispatch/DRW-0028/T01/code-bundle.json:1`** — 基线实有 488 项，但 `tests/test_capability_claim_binding.py:61` 仍要求 486，`tests/test_code_capability_trace.py:96` 仍比较旧摘要；这是由静态断言即可确定的门禁失败。bundle 的局部绿色收据也未包含派工要求的 13 门禁结果。应由督导授权更新冻结计数与摘要、补齐门禁收据后再收口，不应由 worker 越权修改。