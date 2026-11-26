**结论：R3 不通过。P0: 0 / P1: 4 / P2: 4 / P3: 0。** R2 的 9 条未决项中，5 条 `resolved`，4 条 `open`；另有 4 条新发现。最重要的阻断是：Codex 已核对收据摘要，但最终发布的答案仍可能来自未经该收据绑定的文件。此次仅静态阅读源码、差异和 R2 报告，未修改文件，未运行测试。

**R2 逐条核销**

| R2 finding | 状态 | 核销依据 |
|---|---|---|
| P1-1 最终答复选择 | `resolved` | Codex 用 `is not None` 区分非 assistant 消息与空答复；agy 收到空 assistant 消息也覆盖旧文本。两条空消息路径均有对应断言。`src/codist/channel_adapter.py:357`、`src/codist/channel_adapter.py:375`、`tests/test_review_channel.py:1382` |
| P1-2 收据摘要绑定 | `open` | `_unwrap_codex_receipt` 已核对摘要，但 `review_once` 无条件把 `lens-answer.json` 加入候选。即使收据摘要不匹配，或已验签的 `result` 只是撤回说明，只要旁路文件含合格答案，仍会以该组名义返回。原生 Codex 应只接受已验签收据的 `result`；文件兼容路径限于明确允许的通道。`src/codist/channel_adapter.py:340`、`src/codist/review_channel.py:1207` |
| P1-3 解析前字节预算 | `open` | `stripped[pos:pos + budget]` 按**字符**而非 UTF-8 字节切片。`exc.pos` 也不是实际扫描终点：未闭合字符串可在扫描到末尾后把位置报在开引号处。压力用例虽已含 `"lenses"`，但只断言耗时，不验证交给解码器的字节数。应在解码前限制字节窗口，失败时保守扣除该窗口。`src/codist/review_channel.py:1114`、`tests/test_review_channel.py:1351` |
| P1-4 stdout 截断不取前缀 | `open` | 共用扫描器、超限标记和恰好到界的 EOF 检查均已修复。但二次读取用 `suppress(OSError)` 包住整个循环：若已读到草稿、下一次读取发生 I/O 错误，`truncated` 仍为假，agy 可返回这份草稿。应区分正常 EOF 与读取失败；后者必须丢弃已收集文本。`src/codist/channel_adapter.py:105`、`src/codist/channel_adapter.py:354`、`src/codist/channel_adapter.py:365` |
| P2-6 回退探针分账 | `resolved` | 真实备用探针单列于 `fallback_probes`，标明 `config_source: "agents"`；不追加到原 `attempts`，成功换组前保存原选组及索引。`src/codist/review_channel.py:1191`、`src/codist/review_channel.py:1216` |
| P2-7 内层孤立代理 Unicode | `resolved` | 序列化时单独捕获 `UnicodeEncodeError`，`_extract_lenses` 保留 `encoding_error`；测试断言了诊断内容，而不只是断言失败。`src/codist/review_channel.py:1061`、`src/codist/review_channel.py:1137`、`tests/test_review_channel.py:1358` |
| P2-9 纯夹具单次调用 | `resolved` | 纯夹具在循环前即裁为首组，因此 `ok=False` 后的 `continue` 不会执行第二个 fake；混配真实通道不受此裁剪影响。`src/codist/review_channel.py:1171`、`tests/test_review_channel.py:1427` |
| P2-10 统一安全读取与拒绝 `..` | `resolved` | R2 点名的四个入口均经 `_open_safe`；路径先拒绝 `..`、核对解析后归属，再检查链接；stderr 也有总量上限。硬链接是另一条未处理的边界，单列如下。`src/codist/channel_adapter.py:89`、`src/codist/channel_adapter.py:107`、`src/codist/channel_adapter.py:111`、`src/codist/channel_adapter.py:292` |
| R2 新增 P2：三栏结构不合格时回退 | `open` | 缺 `findings` 已能回退，但 `biz.coverage` 只检查是不是列表。例如其值为 `[{}]`、其余栏目合格时，首组仍被选中，随后才因缺 REQ/AC 被正式校验拒绝，二号组不执行。应在选组前复用正式的格式校验，而不是维护一份较弱的副本；合格答案报告代码问题本身不应触发换组。`src/codist/review_channel.py:1047`、`src/codist/review_lenses.py:246`、`src/codist/review.py:976` |

**新发现**

- **P1 — agy 的终态与最终正文来自两次独立读取。** `src/codist/channel_adapter.py:146` 只对 `{request_hash,state}` 计算摘要；`src/codist/channel_adapter.py:365` 重读 stdout 取正文，不核对该次读取对应的终态或正文摘要。即使两次都正常读到 EOF，只要日志在其间被替换，就可能用第一次的成功状态发布第二次的答案。建议在验证终态的同一次扫描中选定正文，并传递正文或其摘要。
- **P2 — 超长整数会跳出整个回退循环。** `src/codist/review_channel.py:1115` 只捕获 `JSONDecodeError` 和 `RecursionError`。在 Python 默认整数转换限制下，含 `"lenses"` 和超限十进制整数的候选会使 `raw_decode` 抛出普通 `ValueError`，备用通道不再执行。建议将其记为本组解析失败，并覆盖“首组超限、二组成功”的断言。
- **P2 — 临时目录中的硬链接可把根外文件内容带入诊断。** `src/codist/channel_adapter.py:312` 核对普通文件及设备/inode，但不检查链接数；硬链接也满足这些条件。若 `stderr.log` 是指向另一文件的硬链接，`src/codist/channel_adapter.py:390` 会把该文件开头写入失败摘要。建议对通道临时产物要求打开后 `st_nlink == 1`，不满足时不读取、不预览。
- **P2 — 完整 JSON 快速路径绕过 UTF-8 检查。** `src/codist/review_channel.py:1130` 在显式 UTF-8 解码前将原始字节交给 `answer_object`；其内部 `json.loads(bytes)` 可识别 UTF-16/32。结构合格时函数直接返回原字节，非 UTF-8 作答因此可作为正式证据保存。建议在所有解析分支之前统一严格解码 UTF-8。