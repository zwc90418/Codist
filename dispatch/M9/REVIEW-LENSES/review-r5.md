**结论：R5 不通过。P0: 0 / P1: 2 / P2: 3 / P3: 1。** R4 五项中，2 项 `resolved`、3 项 `open`；另有 3 项新发现，计数不重复。仅静态阅读，未修改文件、未运行测试。两个源码文件分别为 398 行和 1413 行，均未超限。

**R4 逐条核销**

| R4 finding | 状态 | 核销依据 |
|---|---|---|
| P1-3：解码窗口预算 | `open` | 短 `{}` 前缀已修：`src/codist/review_channel.py:1125` 在解码前扣整窗，`tests/test_review_channel.py:1376` 也断言了累计字节。但同一入口仍有未记账路径：`:1101` 的 `json.loads(stripped)` 会调用 `raw_decode`，随后 `:1107` 递归并重置预算。可达例子是首尾带不换行空格（U+00A0）的 JSON 字符串，内含约 600 KB 的合法答案：顶层解析失败，`strip()` 后解包成功，内层再扫描一次，仅扫描阶段累计就超过 1 MiB。应让解包和递归共用预算，或消除重复解码。 |
| R4 新 P1：首次终态冻结正文 | `open` | 原生 agy、Codex 已冻结；兼容读取仍有缺口。`src/codist/channel_adapter.py:369` 只有在 `event=result` 的载荷为字典或字符串时才置 `done`，缺载荷的终态之后仍能采纳 `assistant`；即使首次终态合法，后续 `result` 也可在 `:373` 或 `:377` 覆盖正文。应先按事件类型锁定首次终态，畸形或重复终态拒绝，不能更换候选。 |
| R2 新 P2：本轮模式、规则和实际 findings | `open` | 常规快照已传入实际模式和 findings。但 `src/codist/review_channel.py:1043` 用 `splitlines()[0]` 截取快照；正式提示用 `ensure_ascii=False`，合法 diff 中的 U+2028 会让快照被截断。解析失败后，`:1055` 从答案自身的 finding 推导许可规则，未确认的规则因此能先被选中，再被正式校验拒绝，备用组没有机会。应直接传已验证的上下文，不从答案反推规则。合法 P1 的测试在 `tests/test_review_channel.py:1438` 直接调用提取器，未覆盖实际选组。 |
| R4 新 P2-1：解包后的孤立代理 | `resolved` | `src/codist/review_channel.py:1098` 与 `src/codist/review_channel.py:1104` 均严格编码，失败即返回 `encoding_error`，不会把替换字符交给解析器。`tests/test_review_channel.py:1385` 覆盖了双重编码输入。 |
| R4 新 P2-2：紧凑 JSON 被重排版误拒 | `resolved` | `src/codist/review_channel.py:1136` 先按原始字节判限；完整对象在 `:1143` 跳过二次大小判定并返回原始 `raw`。提取分支按实际输出的紧凑字节判限。实现已修；回归用例的区分能力见下。 |

**新发现**

- **P2 — 合法的带说明正文会因键顺序被误拒。** `src/codist/review_channel.py:1086` 优先尝试 `"lenses"` 前最近的 `{`。若未加围栏的正文先写非空 `findings`、后写 `lenses`，首个候选会是最后一个 finding，而非根对象。只要后面的合法证据约 600 KB，这次短对象解码便耗去约 600 KB 预算，轮到根对象时窗口已容不下答案。建议用一次有界扫描定位包住 `lenses` 键的根对象，而不是放宽预算。
- **P2 — 选组仍可早于正式业务校验。** `src/codist/review_channel.py:1053` 向 `_biz` 传 `traces=None` 和空缺陷表，下一行向 `_break` 传空的未声明路径列表。例如 baseline 要求两个 AC，首组选答只覆盖一个：结构预检会放行，`src/codist/review.py:976` 才拒绝，因而不尝试备用组。建议在选定候选前，用本轮同一个 `ReviewLenses.evaluate` 校验，避免维护两套通过条件。
- **P3 — 近上限测试不能检出原回归。** `tests/test_review_channel.py:1392` 为其余字段预留 2048 字节；当前夹具很小，旧版带空格序列化也不会跨过上限。建议按实际序列化长度构造夹具，先断言 `紧凑长度 <= 上限 < 默认序列化长度`，再断言提取结果与原始字节相同。