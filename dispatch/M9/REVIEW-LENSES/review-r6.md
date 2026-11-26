**结论：R6 不通过。P0: 0 / P1: 2 / P2: 4 / P3: 0。** R5 六项中，2 项已核销，4 项仍开放；本轮另发现 2 项 P2，已计入总数。仅做静态复审，未修改文件、未运行测试。`channel_adapter.py` 为 400 行，`review_channel.py` 为 1400 行，均未超限。

**R5 逐项核销**

| R5 finding | 状态 | 核销依据 |
|---|---|---|
| P1-3：解包与递归共用预算 | `open` | `src/codist/review_channel.py:1117` 把整数 `rem` 传入递归，但递归失败时不返回消费量；父层随后仍可用原余额扫描。当内外层都进入候选扫描时，同一余额会花两次。`tests/test_review_channel.py:1378` 的 600 KB 内文没有 `{`，递归层不会向解码器提交候选，因而测不到这条路径。建议成功解包后直接返回递归结果，或让各层共享同一份可扣减预算。 |
| R4 新 P1：兼容读取锁定首次终态 | `open` | stdout 循环已冻结终态后的消息，但 `src/codist/channel_adapter.py:350` 在发现非空 `output.json` 时直接返回，不看 stdout 中是否有重复终态。没有旁文件时，`:356` 又把 `turn.failed` 当成普通结束标记，仍可返回失败前的草稿。兼容路径应先判定终态冲突或失败，再选择正文。 |
| R2 新 P2：真实模式、规则与 findings | `resolved` | 就**选组校验读取的快照**而言，`src/codist/review_channel.py:1043` 仅按 LF 截取，`:1056` 只从快照取规则。`tests/test_review_channel.py:1492` 和 `tests/test_review_channel.py:1508` 分别经 `review_once` 断言合法 P1 留在首组、未确认规则触发回退。实际发给通道的提示仍有独立问题，见下。 |
| R5 新 P2-1：定位包住 `lenses` 的根对象 | `open` | 已闭合的兄弟对象确实会出栈，但 `src/codist/review_channel.py:1087` 用 `rfind('"lenses"')` 选锚，不区分键和值。若合法 finding 的 `message` 恰为 `"lenses"`，其后是 600 KB 的 `evidence`，扫描会先把该 finding 当候选，扣完大段预算后已不足以解析根对象。应在词法扫描中识别对象键，而不是先取最后一次文本匹配。 |
| R5 新 P2-2：选组与正式业务校验一致 | `open` | `src/codist/review_channel.py:1054` 已按快照复用 `_biz`、`_break`、`_arch`，也检查了 baseline 的 `resolved`；但 delta 漏报旧未结项仍能入选。直到 `src/codist/review_lenses.py:398` 执行 `_delta` 才拒绝，此时 `review_once` 已返回，备用组没有机会。应在候选入选前调用同一份 `ReviewLenses.evaluate`。 |
| R5 P3：近 1 MiB 紧凑 JSON 回归测试 | `resolved` | `tests/test_review_channel.py:1405` 构造 9500 条 coverage，分别断言 `compact <= MAX`、`spaced > MAX`，并断言提取结果与 `compact_raw` 逐字节相等。 |

**新发现**
- **P2｜实际发给评审通道的快照仍会被改写。** `src/codist/review_channel.py:1026` 的 `_readonly_prompt` 对整份提示调用 `splitlines()` 再以 LF 拼接，将 JSON 字符串内合法的 U+2028 改成未转义换行。结果是本地选组看到完整快照，评审者收到的却不是合法 JSON。建议只改写提示前两行，原样保留余文；回归断言应解析 `execute` 实际收到的 `req.prompt`。
- **P2｜未知 finding 码会阻断整轮，而不是触发回退。** `src/codist/review_channel.py:1233` 的候选接受条件不检查 `finding.code` 是否已注册。首组给出结构完整但代码未知的 finding 时会直接入选，随后才由 `src/codist/review_report.py:151` 拒绝。建议抽出并复用正式报告的代码白名单校验，在返回候选前检查；覆盖“首组未知码、次组合法”的路径。