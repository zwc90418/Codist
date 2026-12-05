verdict: fail

R13 六项中，**3 项通过，3 项部分修复**。仍有两条路径会让缺少证明的项计入 `inherited`。另有一处新回归，会把应返回 `E_REVIEW_RECORD_STALE` 的输入变成未捕获异常。

## P0

未发现。

## P1

1. **直接重放可以把报告自带的 `exec` 当作受信来源。** `verify_document_receipt` 默认允许省略 `trusted_exec_sha256`。当调用者只传来源回调时，第 1434 行用报告所指 `exec` 的三个字段核对继承行，第 1326 行却仅在传入宿主摘要时才验证信任来源。沿用 R13 的无前报 delta 夹具，若包内 `exec`、收据和继承行都声明同一来源，宽松回调即可让原 `missing` 项计入覆盖。现有反例显式传入了原始宿主摘要，覆盖不到这个调用方式。最小修法是在没有宿主 `expected_inherited`、仅靠回调授予继承时，先要求并验证 `trusted_exec_sha256`，再处理继承行。公开入口还应从已验字节取得解析对象，避免 `_preloaded` 允许分别传入对象与原始字节。[直接入口](F:/codist/src/codist/review_checks.py:1397) · [逐行判定](F:/codist/src/codist/review_checks.py:1434) · [宿主摘要校验](F:/codist/src/codist/review_checks.py:1326) · [现有反例](F:/codist/tests/test_doc_review_run.py:3307)

2. **里程碑单字段内部的原文拼写仍会被误继承。** rev1 的 `title` 写成 `"\u0041"`，证据引用其中六个原文字符 `\u0041`。rev2 写成 `"A"`，回放时只剩确认投影，rev3 恢复 rev1 拼写。用工作区函数做内存核对，三版项摘要相同，rev1 的 `in_slice=True`，rev2 原文没有该引文，`_evidence_preserved` 仍返回 `ok`。第 1579 行保留了整个 JSON 值词元，第 1639 行仅凭区间命中就跳过缺正文节点。最小修法是让跳过条件核对引文能否由投影字段值证明；依赖转义拼写的引文遇到缺正文节点时返回 `prior_evidence_unverifiable`。回归应同时保留现有 `"m1_done"` 单值正例。[值区间](F:/codist/src/codist/review_checks.py:1579) · [缺正文判定](F:/codist/src/codist/review_checks.py:1639) · [现有正例](F:/codist/tests/test_doc_review_run.py:2493)

## P2

1. **缺少 `prior_file_reader` 会抛出 `UnboundLocalError`。** 提供身份匹配的前报、受信执行摘要和作者通道，省略可选的 `prior_file_reader`，即可到达第 1678 行。`not callable(reader)` 为真后，`or` 短路跳过 `exp_mode := …`，同一行的错误消息随即读取未赋值变量。内存核对已复现异常；R13 版本在条件前单独计算 `exp_mode`。最小修法是恢复独立赋值，并从 `document_receipt_inputs` 断言返回 `E_REVIEW_RECORD_STALE` 和空 `inherited`。[当前分支](F:/codist/src/codist/review_checks.py:1678) · [公开入口](F:/codist/src/codist/review_checks.py:1776) · [R13 源码记录](F:/codist/dispatch/DRW-0056/T02/astra-r13.attempt1.log:1819)

## P3

1. **P1-2 的两个回归断言都可能被另一条拒绝条件代偿。** 格式用例同时含有无 `prior_source` 的继承行，即使删掉格式校验也会得到 `STALE`。首读用例让收据和 `exec` 同时失败，且没有断言读取次数。最小修法是用原本能通过、无需继承的历史包单测删除 `receipt.prompt_format`，再分别让收据或 `exec` 单独首读失败，断言失败对象只读一次。[格式用例](F:/codist/tests/test_doc_review_run.py:3314) · [首读用例](F:/codist/tests/test_doc_review_run.py:3326)

## R13 六项契约核对

| R13 项 | 判定 | 核对结果 |
|---|---|---|
| P1-1 逐行绑定受信来源 | 部分修复 | 传入原宿主摘要时，两种 `drop_pf` 情况均有拒绝路径。直接入口仅靠回调时仍可缺少宿主摘要。 |
| P1-2 首读、对象复用与历史格式 | 部分修复 | 历史入口对首读失败或摘要失配返回 `STALE`，成功后复用同一对象；含 `facts_sha256` 的 `exec` 强制核对格式。缺少读取器时抛异常。[首读](F:/codist/src/codist/review_checks.py:1679) · [复用](F:/codist/src/codist/review_checks.py:1718) |
| P1-3 无正文中间版的引文证明 | 部分修复 | 键名、分隔符和跨字段引文已移出区间；单字段内部依赖转义拼写的引文仍可误继承。 |
| P2-1 ARCH 验形一致性 | 通过 | 入口与索引均在关联匹配前检查行类型及显式 `null`。内存核对中，三种非法 ADR 均得到空区间，合法缺省字段保留区间。[索引](F:/codist/src/codist/review_checks.py:1588) · [入口](F:/codist/src/codist/review_checks.py:1789) |
| P2-2 R11 旧摘要公式 | 通过 | 顶层归属映射优先，回退列表排序且保重，`scope` 回退 `title`。按 R11 公式独立复算，与夹具固定摘要及当前兼容函数三者一致。[R11 公式](F:/codist/dispatch/DRW-0056/T02/astra-r11.attempt1.log:691) · [固定摘要](F:/codist/tests/test_doc_review_run.py:2576) |
| P2-3 每个历史节点只算一次旧摘要 | 通过 | 规范摘要失配后才求旧摘要映射，后续行复用同一祖先节点的缓存。夹具断言两项均继承、调用次数为 `1`，并单独检查带新格式标记的 `exec` 拒绝旧摘要。[缓存](F:/codist/src/codist/review_checks.py:1716) · [断言](F:/codist/tests/test_doc_review_run.py:2611) |

本轮未运行测试套件，未写文件。运行证据采用题述结果；上述内存核对使用从工作区源码提取的函数。四个生产文件行数与题述一致。