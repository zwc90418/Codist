verdict: fail

R23 修掉了 R22 的多个原始反例，新包的受信 `exec` 也能区分两种 prompt 完全相同的 CRLF 切法。但仍有两条可复现的误继承路径：相邻任务的空数组可以替代原命中，裸 CR 改为 CRLF 后也可以沿用旧引文。旧包回放另有可确定切口被误判为歧义的情况。

### P1

1. **相邻任务仍能替代无标签的结构命中。** rev1 让 T01、T02 的 `depends_on` 都在独立行写 `[]`，T01 引用自己那一行。rev2 调换任务顺序，并仅将 T01 的拼写改为 `[ ]`。两项摘要均未变，旧行现在属于 T02。内存复核得到来源绑定 `untagged/block`，逐跳返回 `ok`。`used_spans` 能阻止一个目标区间用两次，却无法识别这一次已经换了对象。最小修法是给容器及其定界符保留所属对象和字段路径，按 T01 的 `depends_on` 定位后核对原文。[来源回退](F:/codist/src/codist/review_checks.py:1796) · [目标核验](F:/codist/src/codist/review_checks.py:1846)

2. **以换行结尾的引文既会误继承，也会误派。** 正文分片内，rev1 栏外原文为 `Q\rnext`，申报两行并引 `Q\n`。rev2 改为 `Q\r\nnext`，逐跳仍返回 `ok`，因为目标接受了只到 CR 的半个分隔符。反方向，上游两行均已展示、原文完全未变时，引 `[],\n` 经 `verify_evidence` 通过，目标核验却返回 `changed`，因为末端被限制在上一行正文内。最小修法是让目标复用展示字符到原文区间的映射，核对命中的两个端点，以及换行后的行是否确实展示。[来源映射](F:/codist/src/codist/doc_review.py:204) · [正文末端](F:/codist/src/codist/review_checks.py:1821) · [上游末端](F:/codist/src/codist/review_checks.py:1828)

3. **中间跳缺受信窗口，后续 `cur_changed` 仍能覆盖这个缺口。** rev1 引 `QMARK`，rev2 只有注册摘要，rev3 同一字段写成等价的 `\u0051MARK`。三版项摘要相同。内存调用 `_hops_preserve_item` 返回 `cur_changed`，生产分流会送入 `delta_current`；现有证据无法确定拼写在哪一跳改变。只有 `PLAN_SCHEMA` 且 rev3 恢复原文的已有正反例没有覆盖这个组合。最小修法是保留首个不可核中间跳，后续当前版与祖先的差异不能覆盖它。[缺窗口分支](F:/codist/src/codist/review_checks.py:1928) · [提前返回](F:/codist/src/codist/review_checks.py:1953) · [最终分流](F:/codist/src/codist/review_checks.py:2087)

4. **重复 `id` 的目标侧仍会在确认对象边界前证变。** M1 末字段为 `"to_state":"alpha"   }`，引文 `alpha"   }` 在来源端完整落入 M1。目标仅删去三个空格，按旧引文长度定位的区间便伸出 M1。分别在来源、目标、两侧给 M2 加重复同值 `id`，三种组合均返回 `cur_changed`。目标先比较原文，之后才查对象边界；目标全局索引正常的局部证明分支甚至没有传入 `obj_spans`。最小修法是两侧共用局部准入条件，先定位完整目标区间，越界返回 `unverifiable`，界内再比较。原来的 `alpha"},` 尾逗号用例已修好。[来源准入](F:/codist/src/codist/review_checks.py:1801) · [目标比较顺序](F:/codist/src/codist/review_checks.py:1865) · [局部证明调用](F:/codist/src/codist/review_checks.py:1943)

5. **执行器收到缺少冻结计划的继承分流时，会按新预算切片并沿用旧结论。** 源码上可直接沿用 R23 的预算反例：取能继承 T01 的 `cr_in2_ok`，去掉 `shard_plan`，以 `cr_mpb2 + 12` 执行。该预算经权威入口重新分流时 T01 明确应为 `delta_current`；缺计划时，执行器跳过预算检查，T01 仍在 `inherited` 中。最小修法是有继承项时必须取得与本次执行一致的冻结计划，缺失则回到 `document_receipt_inputs` 重算分流。[执行入口](F:/codist/src/codist/doc_review.py:501) · [重新切片](F:/codist/src/codist/doc_review.py:392) · [两种预算的对照](F:/codist/tests/test_doc_review_run.py:3904)

### P2

1. **旧包会把整组 prompt 已排除的切口也算入歧义。** 正文取 `x×20 + CRLF + Q + LF + Y×100 + CR + Z + LF`。正文预算 25、26 时，第二片分别从偏移 20、21 开始；第三片却分别展示 20、21 个 `Y`。因此，对预算 26 的旧包，首行和第三片合起来已唯一确定切口 21。实际 `replay_shard_plan` 仍给第二片返回 `(20,24)`、`(21,24)` 两个窗口，使 `\nQ` 丢失继承资格。最小修法是用全部已绑定的分片 prompt 约束同一套切法，再对剩余候选求一致。新包直接比对受信清单的路径正确。[旧包切口枚举](F:/codist/src/codist/doc_review.py:122) · [来源一致性判定](F:/codist/src/codist/review_checks.py:1911) · [新包清单核验](F:/codist/src/codist/review_checks.py:1277)

2. **长重叠引文的来源复制量仍是平方级。** 对 256、512、1024 个 `Z` 引用半长字符串，生产 `_norm_evidence` 分别保留了 129、257、513 个独立引文字符串，实际字符总数为 **16,512、65,792、262,656**，与 `(n/2+1)×n/2` 一致。现有断言调用了生产 helper，但来源未传窗口，目标使用五元组走 `full` 分支，只计建表和 KMP 调用次数。KMP 缓存按 `tinfo` 隔离，未发现跨版本串用。最小修法是让绑定共享引文或保存快照区间，并在真实窗口路径统计复制字符数。[逐命中切片](F:/codist/src/codist/review_checks.py:1789) · [缓存归属](F:/codist/src/codist/review_checks.py:1750) · [性能断言](F:/codist/tests/test_doc_review_run.py:3940)

3. **上游引文跨 U+2028 时，未变原文也会被判成截断。** 上游同一字符串含 `REQ-01-A<U+2028>REQ-01-B`，两行都进入摘录。引用展示串 `REQ-01-A\nREQ-01-B`，`verify_evidence` 通过，来源命中枚举却返回 `([], True)`。摘录用 `splitlines()` 去掉 U+2028，位置表用 `rstrip("\r\n")` 将它留在行正文里，导致展示换行映射为空区间。最小修法是按上游摘录实际使用的分行规则计算正文末端，同时保留原分隔符区间。[摘录](F:/codist/src/codist/review_checks.py:1442) · [位置表](F:/codist/src/codist/review_checks.py:1736) · [断口判定](F:/codist/src/codist/review_checks.py:1758)

P0、P3 未发现独立问题。

### R22 七项对照

| R22 项 | R24 判定 | 核对结果 |
|---|---|---|
| P1-1 上游移出 160 字符 | 原项关闭 | 移出前缀、被挤出前十选行均进 `delta_current`；仍在窗口可继承。[断言](F:/codist/tests/test_doc_review_run.py:3555) |
| P1-2 片外同词替代 | 部分关闭 | 带标签词元的两处同词、重叠命中、关联 AC 替代已有逐处核验。无标签容器仍可换成相邻任务，见 P1-1。[词元与 AC 断言](F:/codist/tests/test_doc_review_run.py:3637) |
| P1-3 重复 `id` 局部证明 | 部分关闭 | `alpha"},` 越界进 `delta_missing`，干净 M1 内部互换进 `delta_current`；目标区间才越界时仍误派，见 P1-4。[尾逗号](F:/codist/tests/test_doc_review_run.py:3722) · [字段互换](F:/codist/tests/test_doc_review_run.py:2854) |
| P1-4 无标签跨围栏换行 | 部分关闭 | 原例 `first\nsecond` 的 LF→CRLF 已证变并实派；引文恰以换行结束仍可误继承，见 P1-2。[断言](F:/codist/tests/test_doc_review_run.py:3760) |
| P2-1 栏外 `alpha` | 关闭 | 申报范围包含闭围栏、命中仍在栏外时，按实际命中归属继承。[断言](F:/codist/tests/test_doc_review_run.py:3773) |
| P2-2 引文从换行开始 | 原例关闭，边界部分关闭 | 长行后的前导换行、受信分片从 CRLF 的 LF 起始均有正例。尾端和上游 U+2028 仍有反例。[前导换行](F:/codist/tests/test_doc_review_run.py:3818) · [半 CRLF](F:/codist/tests/test_doc_review_run.py:3893) |
| P2-3 目标逐次复制整词元 | 原复制点关闭，线性要求未关闭 | 目标复用快照内匹配结果；来源长引文复制量仍呈平方增长，见 P2-2。[目标比较](F:/codist/src/codist/review_checks.py:1727) |

前文插入 U+2028 导致带标签命中移行、前置 `😀 ↔ \ud83d\ude00`、`prefix` 外等价转义均保留了正例；`enabled → no longer enabled` 由完整解码值摘要证变。只有 `PLAN_SCHEMA`、末版恢复原文时保持 `delta_missing`，补齐受信 `prior_chain` 后可合法继承。另只读扫描了 52 份 PRD、67 份 ARCH、97 份归档图纸和当前计划，217 份均能建立索引；历史收据的逐包继承资格仍取决于实际窗口。[结构位移](F:/codist/tests/test_doc_review_run.py:2950) · [代理对与转义](F:/codist/tests/test_doc_review_run.py:3497) · [字段证变](F:/codist/tests/test_doc_review_run.py:2926) · [中间版双路径](F:/codist/tests/test_doc_review_run.py:2541)

本轮只读，未写文件、未运行测试。新增反例使用内存中的生产函数核对，P1-5 按公开执行入口静态追踪。16/16、159 项回归和 `git diff --check` 的退出码沿用督导收据。