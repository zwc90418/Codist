**结论：R4 不通过。P0: 0 / P1: 2 / P2: 3 / P3: 0。** R3 的 8 条未决项中，6 条 `resolved`，2 条 `open`；另有 3 条新发现。以上计数不重复计算旧项。仅静态阅读源码、差异、测试代码及 R3 报告，未修改文件，未运行测试。

**R3 逐条核销**

| R3 finding | 状态 | 核销依据 |
|---|---|---|
| 1. P1-2 收据绑定、禁止旁路文件 | `resolved` | `src/codist/review_channel.py:1205` 明确排除 Codex 和 agy；即使已验证正文不是答案，也不会补读 `lens-answer.json`。`tests/test_review_channel.py:1385` 覆盖了这一情形。 |
| 2. P1-3 解码前字节预算 | `open` | `src/codist/review_channel.py:1108` 已按 UTF-8 字节裁窗，失败也扣整窗；但成功时 `src/codist/review_channel.py:1114` 只扣解析前缀。若近上限的文本以几个短小、合法但不是答案的 `{}` 开头，连续调用会反复交付几乎整个后缀，累计超过上限。`tests/test_review_channel.py:1351` 没覆盖这种成功短前缀。应按实际交付的窗口记账，或改为不重复交付后缀的扫描。 |
| 3. P1-4 区分 EOF 与 I/O 失败 | `resolved` | `src/codist/channel_adapter.py:363`、`src/codist/channel_adapter.py:382` 均在 `OSError` 时立即返回读取错误，不返回已收集草稿。`tests/test_review_channel.py:1424` 模拟了先读到正文、再发生错误。 |
| 4. R3 新 P1：终态与正文二次读盘 | `resolved` | 真实适配器把本次选定的正文存入 `ExecResult.last_message`；消费者优先使用这些字节，空正文也不会触发重读。见 `src/codist/channel_adapter.py:273`、`src/codist/channel_adapter.py:352`。扫描内的事件顺序是另一问题，见新发现 1。 |
| 5. R2 新 P2：复用正式结构校验 | `open` | `[{}]` 已能被拒，但 `src/codist/review_channel.py:1043` 固定按 delta 校验，`:1045` 又向 `_arch` 传入空 findings。于是 baseline 的空 `coverage`、缺 `basis` 和观察证据的 P1 架构 finding，仍会先被选中，再在 `src/codist/review.py:976` 被拒，备用组没有机会。应把本轮模式和实际 findings 传给同一套校验；合法的非空 findings 不应触发回退。 |
| 6. R3 新 P2-1：超长整数 | `resolved` | `src/codist/review_channel.py:1112` 与 `src/codist/review_channel.py:1127` 均捕获 `ValueError`；`tests/test_review_channel.py:1372` 构造 5000 位整数，并在 `tests/test_review_channel.py:1396` 断言选中二号组。 |
| 7. R3 新 P2-2：拒绝硬链接 | `resolved` | `src/codist/channel_adapter.py:316` 在已打开的描述符上要求 `st_nlink == 1`；`tests/test_review_channel.py:1435` 检查硬链接目标正文不进入失败摘要。 |
| 8. R3 新 P2-3：解析前严格 UTF-8 | `resolved` | `src/codist/review_channel.py:1124` 在所有 JSON 解析前严格解码原始字节；`tests/test_review_channel.py:1399` 断言 UTF-16 被拒并报告 `非 UTF-8`。 |

**新发现**

- **P1 — 同一趟扫描仍能把终态之后的消息当成本轮正文。** `src/codist/channel_adapter.py:135` 在已收到 agy `result` 后仍更新 `assistant_text`；若终态只有合法收据、没有正文字段，`src/codist/channel_adapter.py:150` 就会选中终态之后的消息。Codex 无 `output.json` 时，`src/codist/channel_adapter.py:162` 对 `turn.completed` 之后的消息也有同一问题。应在终态处冻结正文候选；继续扫描只用于检查截断、重复终态或非法尾随消息，不得再更新正文。
- **P2 — 解包后的孤立代理字符会被改写并作为正式证据接受。** 外层 JSON 字符串可以是合法 UTF-8，但解包后含孤立代理字符。`src/codist/review_channel.py:1108` 用 `errors="replace"` 构造实际提交解析的文本，会把证据字段中的该字符变成 `?`，后续结构校验看到的已不是通道原文。应在字符串解包后严格检查可编码性，失败时报 `encoding_error`，不要用替换后的字节解析。
- **P2 — 合法且未超限的紧凑 JSON 可能被误拒。** `src/codist/review_channel.py:1054` 用默认带空格的格式重新序列化对象，`src/codist/review_channel.py:1058` 再按扩大后的长度判超限；但完整 JSON 成功时实际保存的是原始 `raw`。这样，接近 1 MiB 的合法答案仅因重新排版就会触发换组。完整 JSON 应按实际保存的原始字节判限；需要重新编码的提取分支则按其实际输出字节判限。