verdict: fail

R11 六项中，**3 项通过，3 项部分修复**。A/B 前报替换、跨界引文和重复里程碑 ID 的原反例均已封住。仍有 **3 条 P1** 会让本应缺证或重审的项取得继承资格，T02 暂不能收口。

## P0

未发现。

## P1

1. **新收据仍可进入旧包兼容分支，绕过“无 `prior_source` 不得继承”。** `prompt_format` 只写在收据里，受信 exec 没有绑定它。对于未提供前报的 delta 包，未变项原本为 `missing`，也未进入答卷题面。如果回放时收据缺失 `prompt_format`，该项即使改为引用链上合法前报的 `inherited`，`_verify_edge` 也会走旧包分支。旧分支接受当前排序题面的摘要，`missing` 和 `inherited` 又都排除在派题范围之外，因此受信 exec 和原答卷无法区分这两种情况。最小修法是由**受信 exec** 判定是否允许旧包兼容，并在生产、重放两端统一校验来源。回归用例应保留新 exec 的原始摘要，验证缺少格式字段的收据仍被拒绝。[exec 生成](F:/codist/src/codist/doc_review.py:314) · [继承边](F:/codist/src/codist/review_checks.py:1710) · [题面重建](F:/codist/src/codist/review_checks.py:1440) · [旧格式接受的摘要](F:/codist/src/codist/review_checks.py:1445)

2. **草案附带 `requirement_milestone` 时，修改 `title` 可以不触发重审。** 对合法草案 `M1.title="A"`、`req_refs=["REQ-01"]`，附加顶层 `requirement_milestone={"REQ-01":"M1"}`。形状检查通过，`_item_digests` 随即改读草案中缺失的 `scope`；正式确认仍将 `title` 投影为 `scope`。只读探针确认，同版草案与确认投影的摘要不同，草案把标题从 `A` 改为 `B` 后摘要却相等。若前报引文取未变的里程碑 ID，变更项仍可继承。最小修法是按 `milestones.SCHEMA` 和 `PLAN_SCHEMA` 区分表示，草案统一走 `plan_document` 的归属与标题口径，位置索引使用同一判据。[项摘要](F:/codist/src/codist/review_checks.py:1276) · [位置索引](F:/codist/src/codist/review_checks.py:1575) · [正式投影](F:/codist/src/codist/milestones.py:694)

3. **归属去重后，重复 `req_refs` 的原文仍能充当无正文中间版的引文证明。** rev1 引用完整数组 `["REQ-01", "REQ-01"]`，rev2 只写一次且回放时只有确认投影，rev3 恢复两次。只读探针得到三项结果：rev1 的 `in_slice=True`，rev2 原文没有该引文，`_evidence_preserved` 仍返回 `ok`。原因是项摘要已去重，位置索引却把整个原始数组标为可由摘要证明。最小修法是将草案 `req_refs` 原始数组移出允许跳过缺失正文的区间；引用重复次数、顺序或整段数组的证据，应逐跳核对原文。正常去重后的项摘要可以保留。[摘要归一化](F:/codist/src/codist/review_checks.py:1281) · [草案区间](F:/codist/src/codist/review_checks.py:1578) · [跳过缺失正文](F:/codist/src/codist/review_checks.py:1635)

## P2

1. **ARCH 位置索引的验形依赖短路求值。** 在 R11 的非法 ADR `components=[{}]` 上再加 `req_refs=["R"]`，并让组件覆盖 `R`。普通候选入口仍会拒绝，但 `_slice_spans` 因 `or` 首项为真而跳过 `components` 检查。只读探针得到非空的 `R` 区间，其中包含该非法 ADR。最小修法是在关联匹配前一次验完相关字段，让候选入口与位置索引共用验形规则；给现有反例加上命中的 `req_refs` 即可锁住这个分支。[短路位置](F:/codist/src/codist/review_checks.py:1590) · [入口验形](F:/codist/src/codist/review_checks.py:1789) · [现有断言](F:/codist/tests/test_doc_review_run.py:3024)

2. **已生成的里程碑继承行缺少旧摘要兼容路径。** 若 R11 时 rev1、rev2 都含同样的重复引用，rev2 合法继承后保存的是旧口径 `item_digest`。R12 回放该继承边时，以去重口径重算 rev1，再与历史行直接比较，会拒绝这份原本有效的包。现有测试在本轮代码下生成全部 revision，覆盖不到升级前落盘的摘要。最小修法是固定一份旧包夹具，按历史口径核验旧行保存的摘要，再按当前口径独立核对逐跳内容与引文。[R11 记录的摘要差异](F:/codist/dispatch/DRW-0056/T02/astra-r11.md:23) · [历史行比较](F:/codist/src/codist/review_checks.py:1716) · [现有夹具](F:/codist/tests/test_doc_review_run.py:2463)

## P3

**重复 ID 的直调测试少了两项声称已覆盖的断言。** 测试只检查 `provable=False`。若今后删掉重复 ID 的专属 gap，悬空 `after` 仍可令该断言通过。当前实现确实写入了 `gaps` 和 `blocking`；应分别断言两者含重复 ID 诊断，并保留对悬空 `M1` 的检查。[直调断言](F:/codist/tests/test_doc_review_run.py:2456) · [诊断生成](F:/codist/src/codist/review_checks.py:1769)

## R11 契约核对表

| R11 项 | 判定 | 源码核对结果 |
|---|---|---|
| P1-1 引文全部命中 | 通过 | 从上次命中起点加一继续查找，覆盖重叠命中；每次命中均须完整落入单个区间，逐行相交检查保留。 |
| P1-2 每条继承行绑定受信来源 | 部分修复 | 有来源时三字段逐行比对，A/B 替换被拒；无来源时仍可经未受信的格式标记进入旧分支。 |
| P1-3 重复里程碑 ID | 通过 | 入口定位第二次出现的 `/milestones/1/id`；事实层按原始行检查悬空依赖，并另报重复 ID。 |
| P2-1 空白数组元素 | 通过 | `req_refs`、`after` 共用逐元素 `strip()` 检查，合法 `after=[]` 通过。 |
| P2-2 ARCH 消费前验形 | 部分修复 | 普通入口拒绝 R11 原例；独立位置索引仍可因关联匹配短路而保留非法 ADR 的区间。 |
| P2-3 草案与确认投影摘要一致 | 部分修复 | 普通重复引用的两种表示已一致；草案同名字段、无正文引文证明及旧继承行兼容仍有缺口。 |

本轮未运行测试套件，未写文件。里程碑摘要、三代引文和 ARCH 短路反例均以工作区源码提取的函数在内存中核对；收据格式与旧包兼容问题按生产、重放调用链静态核对。