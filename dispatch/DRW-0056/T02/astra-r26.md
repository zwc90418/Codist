verdict: fail

R25 已删除跨版目标窗口匹配，批准改判的五类用例也都有明确断言。**S4 仍有误继承路径**：上游 REQ 的关联 AC 可以只改原文字节而继续继承，非法 `traces.prd` 也可以被当作等价换钉排除。三态分流另有两处把缺证当成已证变化或身份矛盾。

### P0–P3 问题

未发现 P0。以下反例均来自只读源码追踪。

| 级别 | 反例与实际结果 | 最小修法 |
|---|---|---|
| **P1** | **上游依赖少比了一层。** T01 消费并引用上游 REQ-01，REQ-01 关联 AC-01。等价换钉时，只把上游 AC-01 的 `criterion` 从 `A` 改写为 `\u0041`。消费切片的规范化摘要相同，REQ 对象自身字节也相同。上游分支只取 `cited_oid`，没有读取 AC-01 的原始区间，T01 会误入 `inherited`。本地 PRD 的 REQ 分支已枚举关联 AC。[上游比较](F:/codist/src/codist/review_checks.py:1705) · [本地依赖](F:/codist/src/codist/review_checks.py:1563) · [切片摘要](F:/codist/src/codist/slice_digest.py:317) | 对该项实际消费的上游 REQ 展开关联 AC 与涉及的术语，逐跳比较成员及原始区间。把此例加到换钉夹具，断言 T01 实派。 |
| **P1** | **非法任务 pin 可被整体排除。** 把合法换钉正例中顶层 `prd.rev` 保持为整数 `2`，仅将 T01 的 `traces.prd.rev` 写成 `2.0`。两处都用 Python 字典相等判断，`2.0 == 2` 成立。顶层 pin 通过整数校验，任务 pin 未独立校验，随后整个成员被排除，T01 仍可继承。[一致性检查](F:/codist/src/codist/review_checks.py:1209) · [排除区间](F:/codist/src/codist/review_checks.py:1580) · [整数契约](F:/codist/src/codist/review_checks.py:396) | 先用同一套类型规则校验任务 pin，再比较其身份。只有通过该检查的成员才能登记排除区间。 |
| **P1** | **中间版身份和原文可以取自两份文件。** 图纸 rev2 正本可通过注册哈希检查，而同名 rev2 归档误放了另一版本。机器块加载先选正本，原文加载却先选归档，且归档分支不复核 ID、revision 或哈希。若实际 rev2 只改过 T01 的等价转义，而错放的归档保留 rev1 拼写，rev3 恢复后可误判全链相同。这就是“每处都命中同一个 T01，实际比较的却是另一版对象”的路径。上游材料也在验过展示内容后重新按路径读盘，未把用于归属的字节与已验摘要再绑定。[机器块选择](F:/codist/src/codist/drawing_registry.py:423) · [归档选择](F:/codist/src/codist/review_checks.py:1451) · [拼装中间节点](F:/codist/src/codist/review_checks.py:1722) · [上游重读](F:/codist/src/codist/review_checks.py:1642) | 从同一份已验证字节同时生成机器块和原文索引。上游展示与归属复用同一快照。缺受信原文记 `delta_missing`，已提供原文与绑定矛盾记 `stale`。 |
| **P1** | **无 `schema` 的旧图纸投影可充当上游原文。** 注册器明确兼容省略 `schema` 的历史图纸 JSON。`_reg_material` 读取这种注册投影时，`_slice_spans` 只拒绝显式 `ARTIFACT_SCHEMA`。旧投影里的任务因而可以取得合法 `oid`，并为跨图引文提供继承依据。[旧格式契约](F:/codist/src/codist/drawing_registry.py:171) · [投影判定](F:/codist/src/codist/review_checks.py:1573) | 将材料来源类型传给索引器。注册图纸 JSON 一律按投影处理，包括无 `schema` 的旧件。只有能绑定到实际展示证据的受信正文才能提供原文区间。 |
| **P1** | **缺直接前驱会实际派题。** 保留前版注册记录、让前版机器块不可读，`baseline_block` 即为 `None`。入口虽登记了事实缺口，分流仍因 `same_item=False` 将键追加到 `delta_current`。没有前报时，执行器仍可进入 `_execute_shards`，最后才因已有 finding 失败。因而 `delta_current` 和 `ASSIGNED_KEYS` 都不能保证存在直接变化证据。[前版读取](F:/codist/src/codist/review_checks.py:1867) · [分流](F:/codist/src/codist/review_checks.py:1822) · [派题](F:/codist/src/codist/doc_review.py:435) | 单独区分前版已证无此项、前后摘要已证不同、前版或摘要不可核。前两种可派题，最后一种进 `delta_missing`，并断言适配器未收到该键。 |
| **P1** | **历史收据按本轮 S4 重新定性。** 一份旧 delta 收据若仅因目标选行挤出而实际重审 T01，S4 会判两版对象相同。历史重放于是把 T01 放入 `disallow_current`，将真实作答报为 `stale`。当前执行包没有绑定可区分这两种继承策略的版本。调查 §4 明确要求历史收据按其版本验真。[历史派题重算](F:/codist/src/codist/review_checks.py:1782) · [拒绝历史 current](F:/codist/src/codist/review_checks.py:1387) · [执行包字段](F:/codist/src/codist/doc_review.py:383) · [调查 §4](F:/codist/dispatch/M10/investigation-0056-conservative-rule-result.md:50) | 根据受信策略版本或生效点验历史执行，再用 S4 判断本轮继承资格。保留一份旧策略真实派 `current` 的固定收据作兼容断言。 |
| **P2** | **缺快照和摘要冲突共用 `stale`。** 删除来源包的 `.raw`，读取抛 `KeyError` 即进入 `_stale`，没有观察到任何不相等的字节。现有测试明确要求整轮 `E_REVIEW_RECORD_STALE`，所以绿测锁定了与本次三态要求冲突的行为。[分支](F:/codist/src/codist/review_checks.py:1754) · [现有断言](F:/codist/tests/test_doc_review_run.py:3075) | 将读不到与读到后 SHA、长度或身份不符分开。缺原文保留逐项 `prior_evidence_unverifiable`，篡改件保留 `stale` 和零派发断言。 |
| **P2** | **预算独立性只在重新生成输入时成立。** 大小预算分别规划，三类分流确实相同。但删除计划再换预算执行，代码会清空 `inherited`，将 T01 写成 `missing/shard_plan_budget_mismatch`。测试还要求 T01 从 coverage 消失。冻结计划能阻止派题，不能据此改写已经证明的对象关系。[执行分支](F:/codist/src/codist/doc_review.py:427) · [两种预算正例](F:/codist/tests/test_doc_review_run.py:5159) · [删计划断言](F:/codist/tests/test_doc_review_run.py:5172) | 保留 S4 分流，按新预算从权威输入重建派题计划；若该调用必须拒绝，则单报计划错误并零派发，不把已证继承改判成证据缺失。 |

**P3 — 负例的回放收据未全部断言。** 新 helper 确实调用了 `verify_document_receipt`，但外层逗号、重复键、中间缺原文等负例把返回值赋给 `_`。这些用例证明了生产分流和零派发，尚未锁定回放端的缺口键及错误原因。最小修法是对第三个返回值断言 `ok=False`、对应 coverage 缺键和预期 finding。[回放 helper](F:/codist/tests/test_doc_review_run.py:4861) · [逗号负例](F:/codist/tests/test_doc_review_run.py:4996) · [缺中间原文负例](F:/codist/tests/test_doc_review_run.py:5072)

### S4 四条对照

1. **来源归属：固定受信快照内成立。** 同一对象内多处连续命中可归属；同一展示区间命中 T01、T02 两个 `[]` 则不可核。若来源行只展示 T01 的 `[]`，目标交换两任务顺序仍继承，T01 自身改成 `[ ]` 则实派。重复业务 ID 使索引失效，重复 JSON 键也会被拒；`alpha"},` 的逗号伸出对象、散文命中、候选切口给出不同归属，均不可核。跨快照身份仍有上述 P1。[归属判断](F:/codist/src/codist/review_checks.py:1654) · [相邻任务实派与继承](F:/codist/tests/test_doc_review_run.py:4894) · [跨对象多命中](F:/codist/tests/test_doc_review_run.py:3427)
2. **每跳原文：部分符合。** 本地 REQ 关联 AC、本地跨项引用 M2，以及当前夹具中的合法换钉均有实现。上游依赖范围、任务 pin 类型、历史原文绑定和旧投影仍可导致误继承。
3. **三态：部分符合。** 点名的三代 PRD 反例已修：rev2 缺原文时，rev1 与 rev3 的等价转义差异不会触发实派；补齐 rev2 后才派题；中间已证变化后恢复会记 `prior_chain_changed_intermediate`。前驱整体不可读、缺来源快照、旧策略收据三条路径仍分流错误。[三代缺口](F:/codist/tests/test_doc_review_run.py:5065) · [补包后实派](F:/codist/tests/test_doc_review_run.py:5076) · [中间已变](F:/codist/tests/test_doc_review_run.py:5103)
4. **删除目标窗口：符合。** 两个生产文件中未见 `_str_units`、KMP、`used_spans`、`_span_visible`、目标窗口重搜或重复 ID 局部反证。剩余窗口用于重放来源实际展示内容，`span.find` 枚举的是来源候选。未见按测试名或夹具值放行的分支。[来源窗口](F:/codist/src/codist/doc_review.py:113) · [来源候选](F:/codist/src/codist/review_checks.py:1647)

### 改判表逐条对照

| 批准场景 | 当前断言 |
|---|---|
| `prefixABC → prefix\u0041BC` | 正向明确断言 `delta_current` 且不继承，反向断言逐跳 `changed`。[正向](F:/codist/tests/test_doc_review_run.py:2617) · [反向](F:/codist/tests/test_doc_review_run.py:3449) |
| `😀 ↔ \ud83d\ude00` | 双向均断言 `changed`。证据层级是逐跳函数，没有单独断言这两例的 `ASSIGNED_KEYS`。[双向断言](F:/codist/tests/test_doc_review_run.py:3451) |
| `prior_chain` 数组重数变化 | 直接变化断言 `delta_current`，三代恢复断言具体原因 `prior_chain_changed_intermediate`。[直接变化](F:/codist/tests/test_doc_review_run.py:2526) · [恢复](F:/codist/tests/test_doc_review_run.py:2546) |
| 宽引文跨字段 | 同对象内调换字段、拆散完整引文，断言 `delta_current`；仅改 M2 而保留 M1 连续宽引文，断言 `inherited`。跨项引用 M2 时，修改 M2 的其他成员也改判重审。[宽引文正反例](F:/codist/tests/test_doc_review_run.py:2889) · [跨项引文](F:/codist/tests/test_doc_review_run.py:2920) |
| `alpha"},` 越过对象边界 | 干净来源、干净目标也明确断言 `prior_evidence_unverifiable`，并检查该键未实派。[分流](F:/codist/tests/test_doc_review_run.py:3688) · [实派检查](F:/codist/tests/test_doc_review_run.py:4993) |
| 保留 U+2028 外部位移 | 明确断言引文所属 M1 仍继承。[断言](F:/codist/tests/test_doc_review_run.py:2951) |
| 保留对象内连续宽引文 | 本对象原文未动时，明确断言继承且不进 `delta_current`。[断言](F:/codist/tests/test_doc_review_run.py:2894) |
| 保留合法等价换钉 | T01、REQ-01、AC-01 有正例；直接引用 `traces.prd` 的 T02 有重审和实派断言。非法数值类型的反例仍缺。[三键正例](F:/codist/tests/test_doc_review_run.py:3931) · [引用 pin 的反例](F:/codist/tests/test_doc_review_run.py:5028) |

行数经两种只读计数核对：`review_checks.py` **1897/1920**，`doc_review.py` **479/500**，测试文件 **5188 行、19 项**。19/19、159 项回归及 `git diff --check` 的退出码采用督导收据，本轮未跑测试、未写文件。共享工作区还有 `dispatch.py`、`submit.py`、账本等写集外改动；没有独立的 R25 前后快照可将这些改动归责给本轮。审批所述图纸硬顶差异仍待督导结算。[R25 收据](F:/codist/dispatch/DRW-0056/T02/report-r25.md:42) · [预算批准](F:/codist/dispatch/M10/approval-s4.md:17)