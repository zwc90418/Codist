**结论：R2 不通过。P0: 0 / P1: 4 / P2: 5 / P3: 0。** R1 的 10 条中，2 条 `resolved`、8 条 `open`；另有 1 条新增 P2。最重要的阻断是：真实 adapter 验证的收据与最终解析的答案不保证来自同一份内容，截断日志中的草稿仍可能成为正式报告。本次仅静态阅读源码、差异和用例，未修改文件，未运行测试或复现命令。

**R1 逐条核销**

| Finding | 状态 | 核销依据 |
|---|---|---|
| P1-1 最终答复选择 | `open` | Codex 已过滤非 assistant 角色，但用消息文本的真值决定是否覆盖上一条；最后一条 assistant 消息为空时，旧草稿仍保留。agy 无终态文本字段时也只保存非空 assistant 消息。应区分“不是 assistant 消息”和“最终 assistant 消息为空”，后者必须清除旧答案。`src/codist/channel_adapter.py:159`、`src/codist/channel_adapter.py:360`、`src/codist/channel_adapter.py:375` |
| P1-2 收据验签唯一权威 | `open` | 业务层的显式拆封已删除，但 `_native_terminal` 验证并计算 `receipt_hash` 后，取答层重新读文件或日志，只核对 `request_hash`，不核对已验证的 `receipt_hash`。stdout 两次扫描的范围还不同，同一请求的两份不同回复可分别被验收和发布。应直接传递已验签的答复，或对二次读取强制核对收据摘要。`src/codist/channel_adapter.py:164`、`src/codist/channel_adapter.py:327`、`src/codist/channel_adapter.py:358` |
| P1-3 解析预算 | `open` | 围栏扫描已改为单趟，花括号候选数也已限制。但 `raw_decode` 在未按剩余预算裁剪的文本上运行，失败无论扫描多远都只扣 64；成功按字符而非 UTF-8 字节扣费。新增压力用例没有 `"lenses"`，会提前返回，未覆盖该循环。应在解码**之前**限制可交给解码器的字节。`src/codist/review_channel.py:1109`、`src/codist/review_channel.py:1116`、`tests/test_review_channel.py:1351` |
| P1-4 stdout 总扫描上限 | `open` | 真实执行先由 `_native_terminal` 通过无总量上限的 `_records` 扫 stdout，即使 Codex 输出文件有效也如此。第二次取答虽设 8 MiB 上限，但单次读取可越过剩余预算；恰好到边界时不一定标记截断，已保存的消息又优先于截断错误。应让终态校验与取答共享有界扫描，不能把未读完日志的前缀当作最终答复。`src/codist/channel_adapter.py:88`、`src/codist/channel_adapter.py:153`、`src/codist/channel_adapter.py:341`、`src/codist/channel_adapter.py:361` |
| P2-5 Codex stdout-only 路径 | `resolved` | 输出文件缺失或为零字节时，原生路径会验证 stdout 收据的请求哈希、非空结果及 UTF-8 可编码性。新增用例使用真实 `ChannelAdapter(runner=...)`，且不创建输出文件。`src/codist/channel_adapter.py:164`、`tests/test_review_channel.py:1056` |
| P2-6 回退探针事实 | `open` | 默认执行器已真实探测备用组，也保留了首选组。剩余缺口是 legacy 模式：原探针计划来自 legacy 配置，回退只探测 agents 中的组，未核对它是否就是该计划同索引的组，却把结果追加到原 `attempts`。两份配置的二号组不一致时，报告仍会把它们记为同一计划。应按原计划核对身份，或单独记录带配置来源的执行探针。`src/codist/review_channel.py:866`、`src/codist/review_channel.py:1193`、`src/codist/review_channel.py:1218` |
| P2-7 孤立代理 Unicode | `open` | 外层消息编码异常已能回退，不再直接冒泡。仍缺内层诊断：三栏 JSON 字段含转义的孤立代理时，`_check_lenses_obj` 只返回 `None`；三个栏位都存在时，最终原因甚至是 `lenses 缺少 []`，而不是约定的 `*_encoding_error`。应保留编码失败原因并传给回退记录。`src/codist/review_channel.py:1039`、`src/codist/review_channel.py:1150` |
| P2-8 回退元数据重复 | `resolved` | 详细失败链仅写入 `probe_result["fallback"]`，受 `MAX_GROUPS` 和各文本字段 UTF-8 字节上限约束；两处 proof 只携带组索引，不再复制原因。`src/codist/review_channel.py:1179`、`src/codist/review_channel.py:1216`、`src/codist/review_channel.py:1226` |
| P2-9 混合夹具与纯夹具 | `open` | 混合夹具解析失败后转真实备用组已修复，并有用例。纯夹具的单次调用契约仍不完整：首组返回 `ok=False` 时直接 `continue`，绕过末尾的 `pure_fixture` 判断，继续执行第二个 fake。应在进入循环前就把纯夹具的执行列表限制为首组。`src/codist/review_channel.py:1177`、`src/codist/review_channel.py:1205`、`src/codist/review_channel.py:1231` |
| P2-10 受信根与安全读取 | `open` | 新读取器有叶文件身份核对，但原生终态扫描的 `_records` 和 `_has_denied` 仍直接 `path.open()`，stdout、stderr 没有全程经过安全入口。另外，`_safe_chain` 按词法父链回溯，含 `..` 的路径可在实际目标位于根外时仍回溯到根。应统一读取入口，并在打开前拒绝父级分量、核实目标归属。`src/codist/channel_adapter.py:89`、`src/codist/channel_adapter.py:117`、`src/codist/channel_adapter.py:296` |

**新增 Finding**

**P2 — 首选组返回不可用于评审的三栏对象时，备用组不会执行。** `src/codist/review_channel.py:1131` 只要求 `biz`、`break`、`arch` 是对象；即使缺少必需的 `findings`，`src/codist/review_channel.py:1228` 也会将其作为成功答案返回。真正的结构校验随后才在 `src/codist/review.py:976` 执行，失败时已经退出回退循环。建议在选定通道前调用现有的答案校验逻辑，将**答案格式不合格**记为本组失败；不要把合格答案中报告的代码问题当作换组理由。