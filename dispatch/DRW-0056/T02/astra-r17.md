verdict: fail

**P1　合法的多行引文仍可跨字段继承。** 同一条 `\u0041` 引文，只引用值所在行时，逐跳核验正确返回 `cur_changed`。把证据范围向上扩一行、包含紧邻的空白行后，`verify_evidence` 仍接受引文，但 `_in_spans` 因空白行不与词元相交而提前返回，来源字段标签随之丢失。后续核验退回行上下文比较，返回 `ok`。[证据范围校验](F:/codist/src/codist/doc_review.py:150) · [提前返回](F:/codist/src/codist/review_checks.py:1610) · [上下文回退](F:/codist/src/codist/review_checks.py:1644)

反例中，rev1 将 `"title":` 和值 `"\u0041",` 分行书写，中间留两个空白行，另有 `"from_state":"A"`。rev2 仅互换两个字段名。两版解码值、项摘要和引文附近的行完全相同，但 rev2 的 `title` 已无 `\u0041`。用工作区函数体在内存中核得，单行引用保留 `("scope",)` 标签，扩一行后则得到 `in_slice=False`、`span_tags=None`。前报合格且 pins 等价时，后者会使 `REQ-01` 错入 `inherited`，应进入 `delta_current`。[来源标签](F:/codist/src/codist/review_checks.py:1631) · [继承分流](F:/codist/src/codist/review_checks.py:1751)

**最小修法**是按 `quote` 的实际命中位置收集来源字段标签，独立保留现有的整段 `in_slice` 判定。逐跳核验时，只要来源命中了带标签词元，就必须核对同字段或同一 `after` 索引。为上述多行反例补上 `REQ-01` 进入 `delta_current` 且未进入 `inherited` 的双向断言。

| R16 契约 | 判定 | 核对结果 |
|---|---|---|
| P1 来源字段与 `after[i]` 逐跳锁定 | 部分通过 | 两个单行交换用例均有正确的分流断言，`prefix` 正例也保留了合法继承。多行范围仍可绕过字段锁定。[交换断言](F:/codist/tests/test_doc_review_run.py:2628) · [正例断言](F:/codist/tests/test_doc_review_run.py:2602) |
| P3 注释与受信快照契约一致 | 通过 | 注释已写明提供 rev2 受信快照后可继承。无包时断言 `prior_evidence_unverifiable`，有包时断言进入 `inherited`。[注释](F:/codist/tests/test_doc_review_run.py:2493) · [无包断言](F:/codist/tests/test_doc_review_run.py:2530) · [有包断言](F:/codist/tests/test_doc_review_run.py:2532) |

**P0、P2、P3**　本次复审未发现其他问题。全程只读，反例核对到函数返回值，最终分流按源码确认。16 项、159 项测试及 `git diff --check` 的退出码采用题述证据，未重跑。