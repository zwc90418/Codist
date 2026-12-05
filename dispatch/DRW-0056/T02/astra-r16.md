verdict: fail

R15 P1-1 已修复。P1-2 的缺正文反例和 P2-1 的 `prefix` 正例均已封住，但正文齐全时，仍可用同一里程碑内另一个字段的引文错误授予继承。

**P0**　未发现。

**P1　里程碑引文可以跨字段替代。** `_slice_spans` 将同一需求下的 `title`、`from_state` 等字段区间合并；`_norm_evidence` 只保存需求键；`_evidence_preserved` 随后在该键的所有区间中查找引文。来源版引用的是哪个字段，到下一跳已无法区分。[区间合并](F:/codist/src/codist/review_checks.py:1579) · [证据归一化](F:/codist/src/codist/review_checks.py:1631) · [逐跳查找](F:/codist/src/codist/review_checks.py:1644)

反例中，rev1 的原文是 `"title":"\u0041","from_state":"A"`，评审引用 `title` 中的六个字符 `\u0041`。rev2 写成 `"title":"A","from_state":"\u0041"`。两版解码值和项摘要相同。用工作区函数体做只读内存核对，得到 `in_slice=True`、rev2 原字段无引文、`_evidence_preserved` 返回 `ok`。因此在 pins 等价、前报合格时，`REQ-01` 会进入 `inherited`，本应进入 `delta_current`。[项摘要](F:/codist/src/codist/review_checks.py:1281) · [继承分流](F:/codist/src/codist/review_checks.py:1752)

最小修法是给里程碑词元区间保留字段身份，来源版按证据行锁定字段，后续每跳只在该字段内匹配。`after` 应同时保留元素位置。用上述交换拼写的用例断言 `REQ-01` 进入 `delta_current` 且不在 `inherited`，并保留现有 `prefix` 正例。

**P2**　未发现独立问题。

**P3　测试注释仍写着旧契约。** 第 2493 行称缺少 rev2 正文仍可合法继承，但同一测试第 2530 行已断言 `prior_evidence_unverifiable`。将注释改为“提供 rev2 受信快照后可继承”即可。[旧注释](F:/codist/tests/test_doc_review_run.py:2493) · [实际断言](F:/codist/tests/test_doc_review_run.py:2530)

| R15 契约 | 判定 | 源码与断言核对 |
|---|---|---|
| P1-1 关闭执行重放时拒绝仅凭回调继承 | 通过 | 无 `expected_inherited` 时，`psrc_ok` 为假，继承行在写入覆盖前被拒。回归同时断言 `E_REVIEW_RECORD_STALE` 和 `REQ-01` 未计入覆盖。[判定](F:/codist/src/codist/review_checks.py:1434) · [断言](F:/codist/tests/test_doc_review_run.py:3392) |
| P1-2 缺正文投影拒绝继承，有快照时逐跳核验原字段 | 部分通过 | 仅有 `PLAN_SCHEMA` 时返回 `unverifiable`；双向拼写及 `"m1_done"` 有包、无包对照均有断言。有快照时仍存在上述跨字段替代。[缺正文分支](F:/codist/src/codist/review_checks.py:1639) · [快照对照](F:/codist/tests/test_doc_review_run.py:2528) · [反向拼写](F:/codist/tests/test_doc_review_run.py:2582) |
| P2-1 引文外转义不触发重审 | 原反例通过 | `prefix` 在两版 `title` 的原始词元内均可命中，测试同时断言合法继承且未进 `delta_current`。字段归属回归已列为本轮 P1。[正例](F:/codist/tests/test_doc_review_run.py:2598) |

本轮未写入文件或运行测试套件。跨字段反例仅执行了从源码提取的相关函数体；16 项、159 项测试及 `git diff --check` 的退出码采用题述证据。