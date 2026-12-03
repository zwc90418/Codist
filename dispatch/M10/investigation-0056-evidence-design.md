# 独立调查：DRW-0056/T02 文档 delta 继承的证据保留判据（是否可根治）

你是只读设计评审者（`gpt-6.2-astra`，`high`，只读沙箱，不要跑测试套件、不要写文件）。只回答设计问题，不改代码。

## 背景

`src/codist/review_checks.py` 的 T02 逻辑要给「文档类评审的 delta 继承」判：某需求项在上一版被独立评审覆盖（有前报收据），这一版项摘要与相关输入未变时，可继承覆盖；否则列缺口。已连续 17 轮评审，每轮都在同一处发现新绕过。最新 R18 结论见 `dispatch/DRW-0056/T02/astra-r18.md`（请先读），R17 见 `astra-r17.md`。

现状机制（行号以当前树为准）：

- `_slice_spans`（L1575–L1594）把机器块 JSON 解析成 `{("req_refs", req): [(start, end, tag)]}`；里程碑的标量字段被切成词元区间，tag 形如 `(mid, "scope")`、`(mid, "from_state")`、`(mid, "after", i)`、`(mid, "rm", rq)`；PRD/ARCH/图纸多为整对象区间，tag 为 None。
- `_in_spans`（L1606–L1613）在原始 JSON 文本里找 `quote`，把命中位置覆盖到的词元标签收进 `span_tags`，并用 `tags_exact` 表示「命中完全落在同一词元内」。
- `_norm_evidence`（L1620–L1631）保存 `quote/line/end_line/ctx/in_block/in_slice/slice_pair/span_tags/tags_exact`。
- `_evidence_preserved`（L1632–L1645）逐跳判：有 `span_tags` 时只要求「同 tag 的某个词元里还能找到该子串」；`tags_exact=True` 时连 `_line_ctx` 都不比；无标签时退回行上下文。
- 上游项摘要（`_item_digests`）只覆盖解码后的值，所以「原文拼写互换、解码值相同」时项摘要不变，全靠证据判据兜底。

## R18 的四条（请自行核对是否准确）

1. **P1：词元表建立失败即全空表。** 文本含 U+2028 时，`_text_info` 用 `splitlines()` 拆行（会按 U+2028 拆），再以 LF 重组，导致 `_slice_spans` 解析失败返回空表；于是 `span_tags=None/in_slice=False`，逐跳退回 `_line_ctx` 并放行。
2. **P1：宽引文两处各过一半。** 引文跨两个词元时 `tags_exact=False`，原位置 `_line_ctx` 相同即放行；完整引文其实只在另一个字段出现。
3. **P1：跨项残留短词。** 来源引用 `M2.title` 的 `enabled`；rev2 把标题改成 `no longer enabled`（仍含子串），`REQ-01` 项摘要不变、标签在，逐跳跳过上下文，误继承。
4. **P2：无关字段变化误拒。** 仅另一个里程碑的 `to_state` 加 U+2028，目标词元表整体变空，合法未变引文被判 `cur_changed`。

## 待验证的根治方案（请判是否成立，不要默认接受）

A. **只按 LF 拆行**：`text.replace("\r\n","\n").replace("\r","\n").split("\n")`，让 U+2028 留在 JSON 字符串内，`_slice_spans` 正常；行号与偏移仍按 LF 行计。
B. **证据绑定改为「被引词元的原文 token 哈希」**：对带 tag 的词元（里程碑标量字段），在生成端记录该引文覆盖到的每个 `(tag, sha256(该词元原文))`；逐跳时要求目标版本存在同 tag 词元且其 token 哈希逐一相等。不再做「同 tag 里还能找到子串」的重搜，也不因 `tags_exact` 跳过上下文。引文跨空白行/多行不影响，只要覆盖的词元集合与原文一致。
C. **索引失败不再回退上下文**：机器块内引文若 `_slice_spans` 失败或引文未覆盖任何带 tag 词元（且引文位于机器块内），返回 `unverifiable`（拒绝继承），不回退 `_line_ctx`；机器块外的散文引文仍走原 `_line_ctx`。
D. 无 tag 的整对象区间（PRD/ARCH/图纸）保持现有逻辑不动，避免扩大改动面。

## 请回答

1. B 是否足以关闭 R18 的 P1-1/2/3 与 P2？给出反例思路（若你能想到）或证明其封闭性：token 哈希相等 + tag 相等 ⇒ 被引原文与来源完全一致；是否存在「同 tag 不同位置」或「同一 token 内引文偏移变化」仍被误判的情形？若需要，加上 token 内相对偏移是否就够？
2. B 会不会误杀合法继承？列出会从「继承」变成「重审」的正当场景（例如同一字段仅空白/转义变化、宽引文覆盖无关键、`PLAN_SCHEMA` 确认投影与草案投影切换），并判断这些误杀是否可接受（REQ-208 要求「相关输入未变」）。
3. A 的 LF-only 拆行是否与 `l_offs`、`_line_ctx`、`verify_evidence` 的行号语义一致？有无别处依赖 `splitlines()` 的 Unicode 行为？
4. 该方案是否仍属 `REQ-208`（宿主逐项核对快照、证据位置与适用 rubric；delta 仅在项与相关输入未变且有可复核前版独立收据时继承）范围内？是否需要图纸 amend / 新任务，还是 T02 写集内即可完成？
5. 行数：`review_checks.py` 硬上限 1817（当前 1817/1817）。B 是否可能净减行（删 `tags_exact`/子串重搜/部分 `_line_ctx` 分支）？给出最小实现要点（改哪几个函数、记录哪些字段、保留哪些分支），不要写完整代码。

## 输出格式

`verdict: sound | sound-with-changes | unsound`，然后：
- 对 1–5 逐条回答；
- 若 sound-with-changes，给出必须的修正点；
- 若 unsound，给出你认为能根治的替代判据，并说明为什么它不会重蹈「子串匹配」的覆辙。
