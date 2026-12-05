verdict: fail

R14 四项中，P2-1 和 P3-1 已通过。两条 P1 的原反例均已封住，但公开重放仍有一条绕路，里程碑引文也仍有一条误继承路径。

## P0

未发现。

## P1

1. **关闭执行重放后，仅凭回调仍可把继承项计入覆盖。** 沿用第 3352 行的自洽伪造包，唯一改动是传入 `require_execution=False`。此时入口跳过 `exec` 读取，`psrc_ok` 直接为真，宽松回调通过后，第 1436 行就把原 `missing` 项加入 `verified_cov`。公开入口最终仍返回同一个 `ok` 和 `coverage`。历史入口固定传 `True`，不受这条绕路影响。最小修法是在处理 `inherited` 行时，若没有 `expected_inherited`，任何模式都必须核对宿主摘要和 `exec.prior_source`。关闭执行重放时可直接拒绝仅靠回调的继承。回归应同时断言 `STALE` 和目标项未计入覆盖。[执行开关](F:/codist/src/codist/review_checks.py:1397) · [继承判定](F:/codist/src/codist/review_checks.py:1434) · [现有夹具](F:/codist/tests/test_doc_review_run.py:3352)

2. **里程碑只检查来源版的拼写，缺正文的中间版仍可能丢失原文引文。** 将现有反例反向排列：rev1 的 `title` 为 `"A"`，引用完整词元 `"A"`；rev2 写成 `"\u0041"`，只保留确认投影；rev3 恢复 `"A"`。三版解码值和项摘要相同。rev1 满足 `plain`，rev2 因 `tinfo is None` 被直接跳过，rev3 再次命中，于是该项进入 `inherited`。如果提供同一份 rev2 正文，第 1644 行却会发现原引文消失。**仅仅少提供一份证据，就能把拒绝变成继承。** 最小修法是在缺正文节点要求能证明目标字段原始拼写的受信快照或词元摘要；只有解码后的投影时返回 `prior_evidence_unverifiable`。现有 `"m1_done"` 正例若要求证明逐字原文，也需为 rev2 提供这种证明。[来源词元](F:/codist/src/codist/review_checks.py:1576) · [缺正文分支](F:/codist/src/codist/review_checks.py:1639) · [计入继承](F:/codist/src/codist/review_checks.py:1752) · [现有正例](F:/codist/tests/test_doc_review_run.py:2522)

## P2

1. **正文齐全时，引文以外的转义也会触发重审。** rev1 的 `title` 写成 `"prefixABC"`，证据只引用 `prefix`；rev2 写成 `"prefix\u0041BC"`。两版字段值相同，`prefix` 在两版原文的同一字段内均可逐字定位。但 `plain` 会排除 rev2 的整个词元，第 1644 行因此返回 `cur_changed`，最终把该项放入 `delta_current`。最小修法是区分两种检查：有正文时在对应字段的原始词元内查找引文；缺正文时才判断投影能证明什么。用这两个字面量可单独锁定回归。[区间过滤](F:/codist/src/codist/review_checks.py:1579) · [原文查找](F:/codist/src/codist/review_checks.py:1644) · [重审分流](F:/codist/src/codist/review_checks.py:1753)

## P3

未发现独立问题。

## R14 契约核对表

| R14 项 | 判定 | 源码核对结果 |
|---|---|---|
| P1-1 受信 `exec` 与已验字节 | 部分通过 | 默认执行重放已要求宿主摘要，公开入口已移除 `_preloaded`。历史重放从缓存的已验字节重新解析收据与 `exec`。关闭执行重放时仍可仅凭回调授予覆盖。[历史重放](F:/codist/src/codist/review_checks.py:1719) |
| P1-2 里程碑转义词元 | 部分通过 | `title` 等单值、`after` 元素及确认计划归属值均使用 `plain`。原测试覆盖了来源版带转义的方向；反向拼写变化仍可误继承。[端到端断言](F:/codist/tests/test_doc_review_run.py:2567) |
| P2-1 缺少前报读取器 | 通过 | `exp_mode` 在短路判断前独立赋值。公开入口用例传入匹配前报、宿主摘要和作者通道，断言 `STALE` 且 `inherited == {}`。[实现](F:/codist/src/codist/review_checks.py:1678) · [断言](F:/codist/tests/test_doc_review_run.py:3389) |
| P3-1 回归断言去除代偿 | 通过 | 格式用例先证明无继承行的同一基线包可通过，再只删除收据格式字段并更新绑定。首读用例分别让收据或 `exec` 单独失败，并断言失败路径恰好读取一次。[格式对照](F:/codist/tests/test_doc_review_run.py:3364) · [首读计数](F:/codist/tests/test_doc_review_run.py:3387) |

本轮为只读源码复核，未运行测试套件或写入文件。16 项和 159 项测试的退出码采用题述证据。