verdict: fail

R18 的 P1-2、P1-3、P2 已按真实入口的断言关闭。P1-1 的两个变体都已阻止误继承，但重复 `id` 变体进入 `delta_missing`，未达到本次要求的 `delta_current`。此外，复核发现散文移入机器块、上游摘录截断、历史正文换行归一化三条误继承路径。

### P1

1. **原散文引文移入索引失败的机器块后，仍可继承。** rev1 在围栏外放一段 JSON 示例，引用其中的 `alpha`。rev2 把这段示例变成正式机器块，保持引文及邻行，并在远处的 M2 重复同值 `id`。两版均通过里程碑正文解析。内存复核得到来源 `state="prose"`、目标 `ok=False`，逐跳结果仍为 `ok`。原因是目标索引失败检查排除了 `prose`，随后只比较旧行上下文。最小修法是逐跳确认散文命中仍在围栏外。命中已进入机器块且目标索引失败时应返回 `unverifiable`。混合命中里的 `prose` 绑定也需做同一检查。[来源分类](F:/codist/src/codist/review_checks.py:1616) · [散文绑定](F:/codist/src/codist/review_checks.py:1591) · [逐跳放行条件](F:/codist/src/codist/review_checks.py:1633)

2. **上游摘录第 160 字符处的引文，可以绑定到评审没看到的另一个位置。** 上游每行只展示前 160 字符。反例中，第 160 字符是 `statement` 值里的逗号，第 168 字符是行末 JSON 成员分隔逗号，下一行以 `"title"` 开始。跨行引文在展示区通过验证，`_norm_evidence` 却在完整行中绑定了第 168 字符的逗号。rev2 仅把第 160 字符改写为等价的 `\u002c`。内存复核中，目标摘录已无法验证原引文，逐跳仍返回 `ok`。错位发生在**来源绑定生成时**。最小修法是把已验证摘录的可见字符区间传入归一化，若一次展示命中跨过了原文中被截掉的字符，就记为 `unverifiable`。[摘录截断](F:/codist/src/codist/review_checks.py:1427) · [展示验证](F:/codist/src/codist/doc_review.py:153) · [来源归一化](F:/codist/src/codist/review_checks.py:1611)

3. **历史正文读取会折叠换行，导致同一处多行引文既可误放，也可误拒。** `_registered_text` 和 `_reg_material` 使用 `read_text()`，会把 CRLF、裸 CR 转成 LF。对图纸同一任务内、原位置不动的双行 `obj_slice` 引文，内存复核得到：`LF → CRLF → LF` 返回 `ok`，三版全是 CRLF 反而返回 `mid_changed`。直接保留中间版原始换行时，两项判定均反转。最小修法是两处均从字节按 UTF-8 解码，再交给 `_text_info`。这个问题不需要字段互换就能触发。[历史正文读取](F:/codist/src/codist/review_checks.py:1438) · [上游正文读取](F:/codist/src/codist/review_checks.py:1602) · [中间版入口](F:/codist/src/codist/review_checks.py:1649)

4. **重复 `id` 反例没有触发当前版重审。** 测试明确断言 `delta_missing[REQ-01] == "prior_evidence_unverifiable"`。执行器只把 `delta_current` 里的项送去本轮评审，两种分流有实际行为差异。要同时满足两条验收要求，可以保留全局索引失败的判定，另对无歧义的 M1 引文做局部核验：能独立证明字段互换时送 `delta_current`，仍无法定位时保留 `delta_missing`。回归应分别锁住这两个出口。[重复成员断言](F:/codist/tests/test_doc_review_run.py:2791) · [分流](F:/codist/src/codist/review_checks.py:1743) · [实际派题](F:/codist/src/codist/doc_review.py:199)

### P2

1. **同一物理行跨分片时，未展示的同词会导致合法继承被拒。** 在紧凑 JSON 的同一行，让 M1、M2 的标题都含 `QMARK`，两处落在不同分片。`REQ-01` 所在分片只看到 M1 的那一次，`verify_evidence` 通过。归一化却同时绑定 `(M1, scope)` 和 `(M2, scope)`，仅改 M2 就实得 `cur_changed`。最小修法是沿用重放已验证的分片索引及 `start_byte/end_byte`，只枚举该分片展示范围内的候选。范围内确有多次命中时，继续要求全部保留。[分片行表](F:/codist/src/codist/doc_review.py:103) · [重放验证](F:/codist/src/codist/review_checks.py:1403) · [整行枚举](F:/codist/src/codist/review_checks.py:1618)

2. **`ok=True` 不能证明所有已索引集合的结构有效。** 例如 `_slice_spans("prd", '{"requirements":[null,{"req_id":"REQ-01"}]}')` 实际返回 `ok=True` 和部分区间表。PRD 推导式静默跳过了 `null`，图纸的部分条目也有相同模式。这是索引器本身的契约缺口，本次未证实该样例能通过正式注册。最小修法是在构造区间前校验参与索引的数组元素，形状错误统一置 `bad`，保留合法无标签对象的成功状态。[PRD 区间](F:/codist/src/codist/review_checks.py:1517) · [图纸区间](F:/codist/src/codist/review_checks.py:1533)

3. **短引文多次命中同一字段会产生平方级工作量。** 标题含 256 个 `Z`、引文为 `Z` 时，来源归一化对同一词元重建了 256 次字符边界，累计扫描 66,048 个字符。逐跳核验还会重复构建。最小修法是每个快照按物理词元缓存 `_str_units`，各次命中复用边界表。[来源端](F:/codist/src/codist/review_checks.py:1586) · [逐跳端](F:/codist/src/codist/review_checks.py:1595)

### R18 四例对照

四组回归均先经 `run_document_review` 生成前报，再经 `document_receipt_inputs` 检查 rev2 分流。

| R18 项 | 真实入口断言 | 判定 |
|---|---|---|
| P1-1 · U+2028、重复 `id` | U+2028 加字段互换进入 `delta_current`，排除 `inherited`。重复 `id` 加互换进入 `delta_missing`，也排除 `inherited`。[U+2028](F:/codist/tests/test_doc_review_run.py:2762) · [重复成员](F:/codist/tests/test_doc_review_run.py:2791) | 部分关闭 |
| P1-2 · 宽引文分处匹配 | 原处邻行、项摘要均相等，末尾补回 `title` 仍进入 `delta_current`。完整连续命中保留时进入 `inherited`。[断言](F:/codist/tests/test_doc_review_run.py:2861) | 关闭 |
| P1-3 · 跨项残留短词 | `M2.title` 从 `enabled` 变为 `no longer enabled`，`REQ-01` 摘要相等仍进入 `delta_current`。仅改 `M2.to_state` 时继承。[断言](F:/codist/tests/test_doc_review_run.py:2887) | 关闭 |
| P2 · 无关字段加 U+2028 | M2 位于 M1 前面，插入 U+2028 使 M1 展示行号移动，未变引文仍继承。同轮改掉被引拼写则进入 `delta_current`。[断言](F:/codist/tests/test_doc_review_run.py:2911) | 关闭 |

### 其余重点核对

- **偏移与转义。** 对直接从候选字节解码的正文，内存核对中 CRLF、裸 CR、U+2028、U+2029 的跨行命中均映回预期原文区间。`prefixABC ↔ prefix\u0041BC` 引 `prefix` 双向均为 `ok`，非 BMP 字符与等价代理对转义位于引文之前时也双向通过。已确认的错位在截断摘录和历史正文读取两处。[行映射](F:/codist/src/codist/review_checks.py:1564) · [字符边界](F:/codist/src/codist/review_checks.py:1547)
- **有效里程碑标签。** 重复逻辑 tag 会令整个索引失败。对正确展示范围内的带标签命中，宽引文先由首词元锚定一段连续原文，再比较这段原文内全部交叠标签的顺序、摘要及相对区间。源码中未发现能让两个位置各满足半段的分支。[重复标签](F:/codist/src/codist/review_checks.py:1522) · [宽引文核验](F:/codist/src/codist/review_checks.py:1596)
- **中间快照。** 两条路径都有真实入口断言。同一 `to_state` 引文仅有 `PLAN_SCHEMA` 投影时进入 `delta_missing`，通过 `prior_chain` 提供受信 rev2 快照后进入 `inherited`。这项修复成立。[双向断言](F:/codist/tests/test_doc_review_run.py:2528)
- **报告 §6。** 报告如实披露了 PRD、ARCH、图纸 `obj_slice` 仍在整对象区间内重搜，以及 REQ 与关联 AC 之间互换拼写的风险。其“四类文档的索引失败防线”表述仍需收窄，原散文移入失败机器块的反例已穿过该防线。[报告 §6](F:/codist/dispatch/DRW-0056/T02/report-r19.md:48)

P0、P3 未发现独立问题。本次只读复核未写文件、未运行测试套件。新增反例核到生产函数的逐跳返回值，最终分流按源码核对。16 项、159 项回归及 `git diff --check` 的退出码采用督导收据，`review_checks.py` 的 1807 行已独立核实。